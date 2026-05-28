"""
config.py — Centralised configuration for SOC AI Assistant (Google Gemini edition).
All values are read from the .env file (or environment variables).
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Resolve paths relative to backend/
BASE_DIR = Path(__file__).resolve().parent.parent   # → backend/

load_dotenv(BASE_DIR / ".env")


class Config:
    # ── Google Gemini ────────────────────────────────────────────────────────────
    GOOGLE_API_KEY: str = os.getenv("GOOGLE_API_KEY", "")
    CHAT_MODEL: str = os.getenv("CHAT_MODEL", "gemini-2.0-flash")
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "models/text-embedding-004")

    # ── Server ───────────────────────────────────────────────────────────────────
    APP_HOST: str = os.getenv("APP_HOST", "0.0.0.0")
    APP_PORT: int = int(os.getenv("APP_PORT", "8000"))
    DEBUG: bool = os.getenv("DEBUG", "true").lower() == "true"

    # ── Paths ────────────────────────────────────────────────────────────────────
    DATA_DOCS_DIR: Path = BASE_DIR / os.getenv("DATA_DOCS_DIR", "data/docs")
    DATA_LOGS_DIR: Path = BASE_DIR / os.getenv("DATA_LOGS_DIR", "data/logs")
    CHROMA_DB_DIR: Path = BASE_DIR / os.getenv("CHROMA_DB_DIR", "vectorstore/chroma_db")

    # ── ChromaDB ─────────────────────────────────────────────────────────────────
    CHROMA_COLLECTION: str = os.getenv("CHROMA_COLLECTION", "soc_knowledge")

    # ── Splitter ─────────────────────────────────────────────────────────────────
    PDF_CHUNK_SIZE: int = int(os.getenv("PDF_CHUNK_SIZE", "1000"))
    PDF_CHUNK_OVERLAP: int = int(os.getenv("PDF_CHUNK_OVERLAP", "200"))
    LOG_CHUNK_SIZE: int = int(os.getenv("LOG_CHUNK_SIZE", "500"))
    LOG_CHUNK_OVERLAP: int = int(os.getenv("LOG_CHUNK_OVERLAP", "50"))

    # ── Retrieval ────────────────────────────────────────────────────────────────
    RETRIEVER_K: int = int(os.getenv("RETRIEVER_K", "6"))

    # ── MongoDB ──────────────────────────────────────────────────────────────────
    MONGO_URI: str = os.getenv("MONGO_URI", "mongodb://localhost:27017/soc_assistant")

    # ── Auth0 ────────────────────────────────────────────────────────────────────
    AUTH0_DOMAIN: str = os.getenv("AUTH0_DOMAIN", "")
    AUTH0_AUDIENCE: str = os.getenv("AUTH0_AUDIENCE", "")
    AUTH0_CLIENT_ID: str = os.getenv("AUTH0_CLIENT_ID", "")
    AUTH0_ENABLED: bool = bool(os.getenv("AUTH0_DOMAIN", "").strip())


config = Config()

