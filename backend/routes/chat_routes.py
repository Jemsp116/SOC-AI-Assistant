"""
chat_routes.py — FastAPI router for all SOC Assistant endpoints.
"""
import os
import shutil
import logging
import tempfile
from typing import Optional

from fastapi import APIRouter, HTTPException, UploadFile, File, Form, BackgroundTasks
from pydantic import BaseModel

from src import log_analyzer, rag_chain, vector_db
from src.loader import load_all_documents, load_uploaded_log
from src.splitter import split_documents, split_log_documents
from src.log_analyzer import analyze_log, summarize_threats

logger = logging.getLogger(__name__)
router = APIRouter()


# ── Pydantic Models ────────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    question: str
    session_id: Optional[str] = "default"


class ChatResponse(BaseModel):
    answer: str
    sources: list
    session_id: str


class IngestResponse(BaseModel):
    message: str
    chunks_added: int
    collection_count: int


class StatusResponse(BaseModel):
    status: str
    collection_count: int
    model: str


# ── Health & Status ────────────────────────────────────────────────────────────

@router.get("/health", tags=["System"])
async def health_check():
    """Quick liveness probe."""
    return {"status": "ok", "service": "SOC AI Assistant"}


@router.get("/status", response_model=StatusResponse, tags=["System"])
async def get_status():
    """Return system status and vector store stats."""
    from src.config import config
    count = vector_db.collection_count()
    return StatusResponse(
        status="ready" if count > 0 else "empty — POST /api/ingest to load documents",
        collection_count=count,
        model=config.CHAT_MODEL,
    )


# ── Chat ───────────────────────────────────────────────────────────────────────

@router.post("/chat", response_model=ChatResponse, tags=["Chat"])
async def chat(request: ChatRequest):
    """
    Send a question to the SOC RAG assistant.
    Returns the AI answer with source references.
    """
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    try:
        result = rag_chain.ask(request.question)
        return ChatResponse(
            answer=result["answer"],
            sources=result["sources"],
            session_id=request.session_id or "default",
        )
    except Exception as e:
        logger.error(f"Chat error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Chat failed: {str(e)}")


@router.post("/chat/reset", tags=["Chat"])
async def reset_chat():
    """Reset conversation memory (start a fresh session)."""
    rag_chain.reset_chain()
    return {"message": "Conversation memory cleared."}


# ── Ingestion ──────────────────────────────────────────────────────────────────

@router.post("/ingest", response_model=IngestResponse, tags=["Ingestion"])
async def ingest_documents(background_tasks: BackgroundTasks):
    """
    Ingest all documents from data/docs/ and data/logs/ into ChromaDB.
    Runs document loading → splitting → embedding.
    """
    try:
        docs = load_all_documents()
        if not docs:
            raise HTTPException(
                status_code=404,
                detail="No documents found in data/ directories. Add PDFs to data/docs/ or logs to data/logs/.",
            )

        pdf_docs = [d for d in docs if d.metadata.get("source_type") == "pdf"]
        log_docs  = [d for d in docs if d.metadata.get("source_type") == "log"]

        pdf_chunks = split_documents(pdf_docs)
        log_chunks = split_log_documents(log_docs)
        all_chunks = pdf_chunks + log_chunks

        count = vector_db.ingest_documents(all_chunks)
        background_tasks.add_task(rag_chain.reset_chain)

        return IngestResponse(
            message=f"Successfully ingested {len(docs)} document(s) into {count} chunks.",
            chunks_added=count,
            collection_count=vector_db.collection_count(),
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ingestion error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {str(e)}")


@router.post("/ingest/reset", tags=["Ingestion"])
async def reset_and_reingest():
    """Reset the ChromaDB collection (clean slate). Call POST /ingest to re-add docs."""
    vector_db.reset_collection()
    rag_chain.reset_chain()
    return {"message": "Collection reset. Call POST /api/ingest to re-ingest documents."}


# ── Log Upload & Analysis ──────────────────────────────────────────────────────

@router.post("/logs/upload", tags=["Logs"])
async def upload_log(
    file: UploadFile = File(...),
    log_type: str = Form("auto"),
    ingest_to_rag: bool = Form(True),
):
    """
    Upload a log file (.log or .txt).
    Runs pattern-based threat analysis and optionally ingests into ChromaDB.
    """
    if not file.filename.endswith((".log", ".txt")):
        raise HTTPException(status_code=400, detail="Only .log or .txt files are accepted.")

    with tempfile.NamedTemporaryFile(delete=False, suffix=".log", mode="wb") as tmp:
        shutil.copyfileobj(file.file, tmp)
        tmp_path = tmp.name

    try:
        with open(tmp_path, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()

        # Auto-detect log type from filename
        detected_type = log_type
        if log_type == "auto":
            fname = file.filename.lower()
            if "auth" in fname:
                detected_type = "auth"
            elif "ufw" in fname:
                detected_type = "ufw"
            elif "nginx" in fname:
                detected_type = "nginx"
            else:
                detected_type = "auth"

        analysis = analyze_log(content, detected_type)
        threat_summary = summarize_threats(analysis)

        rag_status = "skipped"
        if ingest_to_rag:
            docs = load_uploaded_log(tmp_path, file.filename)
            chunks = split_log_documents(docs)
            vector_db.ingest_documents(chunks)
            rag_chain.reset_chain()
            rag_status = f"ingested {len(chunks)} chunks into ChromaDB"

        return {
            "file_name": file.filename,
            "log_type": detected_type,
            "threat_summary": threat_summary,
            "analysis": analysis,
            "rag_status": rag_status,
        }
    finally:
        os.unlink(tmp_path)


@router.post("/logs/analyze-text", tags=["Logs"])
async def analyze_log_text(
    content: str = Form(...),
    log_type: str = Form("auth"),
):
    """Analyze raw pasted log text without file upload."""
    if not content.strip():
        raise HTTPException(status_code=400, detail="Log content cannot be empty.")

    analysis = analyze_log(content, log_type)
    threat_summary = summarize_threats(analysis)
    return {
        "log_type": log_type,
        "threat_summary": threat_summary,
        "analysis": analysis,
    }


# ── Vector Store ───────────────────────────────────────────────────────────────

@router.get("/vectorstore/stats", tags=["VectorStore"])
async def vectorstore_stats():
    """Return ChromaDB collection statistics."""
    count = vector_db.collection_count()
    return {
        "collection_count": count,
        "status": "populated" if count > 0 else "empty",
    }


@router.post("/vectorstore/search", tags=["VectorStore"])
async def semantic_search(query: str, k: int = 5):
    """Run a raw semantic similarity search — useful for debugging retrieval."""
    if not query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty.")

    results = vector_db.similarity_search(query, k=k)
    return {
        "query": query,
        "results": [
            {
                "content": doc.page_content[:400],
                "metadata": doc.metadata,
            }
            for doc in results
        ],
    }
