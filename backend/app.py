"""
app.py — FastAPI application entry point for SOC AI Assistant.
Run from the backend/ directory: python app.py
"""
import logging
import sys
import os

# Ensure backend/ directory is on the Python path so 'src' and 'routes' are importable
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.config import config
from routes.chat_routes import router

# ── Logging ────────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.DEBUG if config.DEBUG else logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s — %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


# ── App ────────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="SOC AI Assistant",
    description=(
        "AI-powered Security Operations Center assistant built with LangChain + RAG. "
        "Analyze logs, query SOPs, and get incident response guidance."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)


# ── CORS ───────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Routes ─────────────────────────────────────────────────────────────────────
app.include_router(router, prefix="/api")


# ── Root ───────────────────────────────────────────────────────────────────────
@app.get("/", tags=["Root"])
async def root():
    return {
        "service": "SOC AI Assistant",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/health",
        "endpoints": {
            "chat":           "POST /api/chat",
            "ingest":         "POST /api/ingest",
            "upload_log":     "POST /api/logs/upload",
            "analyze_text":   "POST /api/logs/analyze-text",
            "status":         "GET  /api/status",
            "vs_stats":       "GET  /api/vectorstore/stats",
            "vs_search":      "POST /api/vectorstore/search",
        },
    }


# ── Startup / Shutdown ─────────────────────────────────────────────────────────
@app.on_event("startup")
async def on_startup():
    """Check vector store on startup and warn if empty."""
    logger.info("🚀 SOC AI Assistant starting up...")
    try:
        from src.vector_db import get_vectorstore, collection_count
        get_vectorstore()
        count = collection_count()
        if count == 0:
            logger.warning(
                "⚠️  Vector store is empty. "
                "POST /api/ingest to load documents before chatting."
            )
        else:
            logger.info(f"✅ Vector store ready — {count} chunks loaded.")
    except Exception as e:
        logger.error(f"❌ Startup error: {e}")


@app.on_event("shutdown")
async def on_shutdown():
    logger.info("👋 SOC AI Assistant shutting down.")


# ── Dev Runner ─────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app:app",
        host=config.APP_HOST,
        port=config.APP_PORT,
        reload=config.DEBUG,
        log_level="debug" if config.DEBUG else "info",
    )
