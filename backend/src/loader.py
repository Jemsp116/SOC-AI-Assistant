"""
loader.py — Document loaders for SOC Assistant.
Handles PDF files (via PyPDFLoader) and plain-text log files.
"""
import logging
from pathlib import Path
from typing import List

from langchain_core.documents import Document
from langchain_community.document_loaders import PyPDFLoader, TextLoader

from src.config import config

logger = logging.getLogger(__name__)


# ── PDF Loader ─────────────────────────────────────────────────────────────────

def load_pdf(path: Path) -> List[Document]:
    """Load a single PDF file and tag each page with metadata."""
    try:
        loader = PyPDFLoader(str(path))
        docs = loader.load()
        for doc in docs:
            doc.metadata["file_name"] = path.name
            doc.metadata["source_type"] = "pdf"
        logger.info(f"Loaded PDF: {path.name} ({len(docs)} pages)")
        return docs
    except Exception as e:
        logger.error(f"Failed to load PDF {path}: {e}")
        return []


# ── Log Loader ─────────────────────────────────────────────────────────────────

def load_log(path: Path) -> List[Document]:
    """Load a plain-text log file and tag with metadata."""
    try:
        loader = TextLoader(str(path), encoding="utf-8", autodetect_encoding=True)
        docs = loader.load()
        log_type = _detect_log_type(path.name)
        for doc in docs:
            doc.metadata["file_name"] = path.name
            doc.metadata["source_type"] = "log"
            doc.metadata["log_type"] = log_type
        logger.info(f"Loaded log: {path.name} ({len(docs)} doc(s))")
        return docs
    except Exception as e:
        logger.error(f"Failed to load log {path}: {e}")
        return []


def _detect_log_type(filename: str) -> str:
    """Infer log type from filename."""
    name = filename.lower()
    if "auth" in name:
        return "auth"
    if "ufw" in name:
        return "ufw"
    if "nginx" in name:
        return "nginx"
    return "generic"


# ── Bulk Loader ────────────────────────────────────────────────────────────────

def load_all_documents() -> List[Document]:
    """
    Load all PDFs from data/docs/ and all logs from data/logs/.
    Returns a combined list of Documents with metadata.
    """
    docs: List[Document] = []

    # Load PDFs
    if config.DATA_DOCS_DIR.exists():
        for pdf_path in config.DATA_DOCS_DIR.glob("*.pdf"):
            docs.extend(load_pdf(pdf_path))
    else:
        logger.warning(f"Docs directory not found: {config.DATA_DOCS_DIR}")

    # Load logs
    if config.DATA_LOGS_DIR.exists():
        for log_path in config.DATA_LOGS_DIR.glob("*"):
            if log_path.suffix in (".log", ".txt") and log_path.stat().st_size > 0:
                docs.extend(load_log(log_path))
    else:
        logger.warning(f"Logs directory not found: {config.DATA_LOGS_DIR}")

    logger.info(f"Total documents loaded: {len(docs)}")
    return docs


def load_uploaded_log(tmp_path: str, original_filename: str) -> List[Document]:
    """
    Load a temporarily saved uploaded log file.
    Preserves the original filename in metadata.
    """
    path = Path(tmp_path)
    docs = load_log(path)
    for doc in docs:
        doc.metadata["file_name"] = original_filename   # override with real name
    return docs
