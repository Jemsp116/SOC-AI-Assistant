"""
log_analyzer.py — Pattern-based log analysis utilities for the SOC Assistant.
Parses auth.log, ufw.log, nginx_access.log and extracts threat indicators.
"""
import re
import logging
from collections import defaultdict, Counter
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

# ── Regex Patterns ─────────────────────────────────────────────────────────────
PATTERNS = {
    "failed_login": re.compile(
        r"(?P<timestamp>\w{3}\s+\d+\s[\d:]+).*Failed password for (?:invalid user )?(?P<user>\S+) from (?P<ip>[\d.]+)"
    ),
    "successful_login": re.compile(
        r"(?P<timestamp>\w{3}\s+\d+\s[\d:]+).*Accepted (?:password|publickey) for (?P<user>\S+) from (?P<ip>[\d.]+)"
    ),
    "ufw_block": re.compile(
        r"(?P<timestamp>\w{3}\s+\d+\s[\d:]+).*\[UFW BLOCK\].*SRC=(?P<src_ip>[\d.]+).*DST=(?P<dst_ip>[\d.]+).*DPT=(?P<dport>\d+)"
    ),
    "nginx_request": re.compile(
        r'(?P<ip>[\d.]+).*\[(?P<timestamp>[^\]]+)\]\s+"(?P<method>\w+)\s+(?P<path>[^\s"]+)[^"]*"\s+(?P<status>\d+)\s+(?P<bytes>\d+)'
    ),
    "sudo_usage": re.compile(
        r"(?P<timestamp>\w{3}\s+\d+\s[\d:]+).*sudo.*:\s+(?P<user>\S+).*COMMAND=(?P<command>.+)"
    ),
}

THREAT_STATUS_CODES = {"400", "401", "403", "404", "429", "500", "502", "503"}
BRUTEFORCE_THRESHOLD = 5   # failed logins from same IP
PORT_SCAN_THRESHOLD = 10   # distinct ports from same IP


# ── Auth Log Parser ────────────────────────────────────────────────────────────

def parse_auth_log(content: str) -> Dict[str, Any]:
    """Parse auth.log content and extract security events."""
    failed_logins: List[Dict] = []
    successful_logins: List[Dict] = []
    sudo_events: List[Dict] = []
    failed_ip_counter: Counter = Counter()

    for line in content.splitlines():
        m = PATTERNS["failed_login"].search(line)
        if m:
            ip = m.group("ip")
            failed_ip_counter[ip] += 1
            failed_logins.append({
                "timestamp": m.group("timestamp"),
                "user": m.group("user"),
                "ip": ip,
            })
            continue

        m = PATTERNS["successful_login"].search(line)
        if m:
            successful_logins.append({
                "timestamp": m.group("timestamp"),
                "user": m.group("user"),
                "ip": m.group("ip"),
            })
            continue

        m = PATTERNS["sudo_usage"].search(line)
        if m:
            sudo_events.append({
                "timestamp": m.group("timestamp"),
                "user": m.group("user"),
                "command": m.group("command").strip(),
            })

    brute_force_ips = {
        ip: count
        for ip, count in failed_ip_counter.items()
        if count >= BRUTEFORCE_THRESHOLD
    }

    threats = []
    for ip, count in brute_force_ips.items():
        threats.append({
            "type": "Brute Force Attempt",
            "severity": "HIGH",
            "ip": ip,
            "failed_attempts": count,
            "description": f"IP {ip} made {count} failed login attempts (threshold: {BRUTEFORCE_THRESHOLD})",
        })

    return {
        "summary": {
            "total_failed_logins": len(failed_logins),
            "total_successful_logins": len(successful_logins),
            "total_sudo_events": len(sudo_events),
            "unique_attacking_ips": len(failed_ip_counter),
            "brute_force_ips": len(brute_force_ips),
        },
        "threats": threats,
        "failed_logins": failed_logins[:50],
        "successful_logins": successful_logins[:20],
        "sudo_events": sudo_events[:20],
        "top_attacking_ips": failed_ip_counter.most_common(10),
    }


# ── UFW Log Parser ─────────────────────────────────────────────────────────────

def parse_ufw_log(content: str) -> Dict[str, Any]:
    """Parse ufw.log and extract blocked connection patterns."""
    blocked_connections: List[Dict] = []
    src_ip_counter: Counter = Counter()
    dst_port_counter: Counter = Counter()

    for line in content.splitlines():
        m = PATTERNS["ufw_block"].search(line)
        if m:
            src = m.group("src_ip")
            dport = m.group("dport")
            src_ip_counter[src] += 1
            dst_port_counter[dport] += 1
            blocked_connections.append({
                "timestamp": m.group("timestamp"),
                "src_ip": src,
                "dst_ip": m.group("dst_ip"),
                "dst_port": dport,
            })

    # Port scan detection
    ip_ports: Dict[str, set] = defaultdict(set)
    for conn in blocked_connections:
        ip_ports[conn["src_ip"]].add(conn["dst_port"])

    threats = []
    for ip, ports in ip_ports.items():
        if len(ports) >= PORT_SCAN_THRESHOLD:
            threats.append({
                "type": "Port Scan Detected",
                "severity": "HIGH",
                "ip": ip,
                "ports_scanned": len(ports),
                "description": f"IP {ip} probed {len(ports)} different ports — likely port scanning.",
            })

    return {
        "summary": {
            "total_blocked": len(blocked_connections),
            "unique_source_ips": len(src_ip_counter),
            "unique_target_ports": len(dst_port_counter),
        },
        "threats": threats,
        "top_blocked_ips": src_ip_counter.most_common(10),
        "top_targeted_ports": dst_port_counter.most_common(10),
        "recent_blocks": blocked_connections[:30],
    }


# ── Nginx Log Parser ───────────────────────────────────────────────────────────

def parse_nginx_log(content: str) -> Dict[str, Any]:
    """Parse nginx_access.log and extract anomalous web traffic."""
    requests: List[Dict] = []
    ip_counter: Counter = Counter()
    status_counter: Counter = Counter()
    path_counter: Counter = Counter()
    threat_requests: List[Dict] = []

    attack_patterns = [
        re.compile(p, re.IGNORECASE) for p in [
            r"\.\./",                            # Path traversal
            r"(union|select|insert|drop|update|delete)\s",  # SQLi
            r"<script",                          # XSS
            r"(etc/passwd|etc/shadow)",          # LFI
            r"(cmd=|exec=|system=)",             # RCE params
            r"\.php\?",                          # PHP injection
            r"wp-admin|wp-login",               # WordPress brute force
        ]
    ]

    for line in content.splitlines():
        m = PATTERNS["nginx_request"].search(line)
        if not m:
            continue

        ip = m.group("ip")
        status = m.group("status")
        path = m.group("path")
        method = m.group("method")

        ip_counter[ip] += 1
        status_counter[status] += 1
        path_counter[path] += 1

        entry = {
            "ip": ip,
            "timestamp": m.group("timestamp"),
            "method": method,
            "path": path,
            "status": status,
            "bytes": m.group("bytes"),
        }
        requests.append(entry)

        is_threat = status in THREAT_STATUS_CODES
        for pat in attack_patterns:
            if pat.search(path):
                is_threat = True
                break
        if is_threat:
            threat_requests.append(entry)

    threats = []
    for ip, count in ip_counter.most_common(5):
        if count > 100:
            threats.append({
                "type": "High Request Volume",
                "severity": "MEDIUM",
                "ip": ip,
                "request_count": count,
                "description": f"IP {ip} made {count} requests — potential DoS or scraping.",
            })

    if threat_requests:
        threats.append({
            "type": "Suspicious Web Requests",
            "severity": "HIGH",
            "count": len(threat_requests),
            "description": f"Detected {len(threat_requests)} requests with attack patterns or error responses.",
        })

    return {
        "summary": {
            "total_requests": len(requests),
            "unique_ips": len(ip_counter),
            "error_requests": sum(v for k, v in status_counter.items() if k in THREAT_STATUS_CODES),
        },
        "threats": threats,
        "status_distribution": dict(status_counter.most_common()),
        "top_ips": ip_counter.most_common(10),
        "top_paths": path_counter.most_common(10),
        "suspicious_requests": threat_requests[:30],
    }


# ── Dispatcher ─────────────────────────────────────────────────────────────────

def analyze_log(content: str, log_type: str) -> Dict[str, Any]:
    """
    Analyze log content based on its type.
    log_type: 'auth', 'ufw', 'nginx'
    """
    log_type = log_type.lower()
    if log_type in ("auth", "auth.log"):
        return parse_auth_log(content)
    elif log_type in ("ufw", "ufw.log"):
        return parse_ufw_log(content)
    elif log_type in ("nginx", "nginx_access.log", "nginx_access"):
        return parse_nginx_log(content)
    else:
        logger.warning(f"Unknown log type '{log_type}', running all parsers.")
        return {
            "auth": parse_auth_log(content),
            "ufw": parse_ufw_log(content),
            "nginx": parse_nginx_log(content),
        }


def summarize_threats(analysis: Dict[str, Any]) -> str:
    """Generate a human-readable threat summary from an analysis result."""
    threats = analysis.get("threats", [])
    if not threats:
        return "✅ No critical threats detected in this log."

    lines = [f"🚨 {len(threats)} threat(s) detected:\n"]
    for t in threats:
        icon = {"HIGH": "🔴", "MEDIUM": "🟡", "LOW": "🟢"}.get(t.get("severity", ""), "⚪")
        lines.append(f"{icon} [{t.get('severity', 'UNKNOWN')}] {t.get('type', 'Unknown Threat')}")
        lines.append(f"   {t.get('description', '')}\n")

    return "\n".join(lines)
