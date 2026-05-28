"""
vector_db.py — ChromaDB persistent vector store operations for SOC Assistant.
Handles: ingest, similarity search, reset, and document count.
"""
import logging
from typing import List, Optional
from functools import lru_cache

import chromadb
from langchain_chroma import Chroma
from langchain_core.documents import Document

from src.config import config
from src.embeddings import get_embeddings

logger = logging.getLogger(__name__)


# ── ChromaDB Client ────────────────────────────────────────────────────────────

def _get_chroma_client() -> chromadb.PersistentClient:
    """Return a persistent ChromaDB client pointed at the configured directory."""
    config.CHROMA_DB_DIR.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(path=str(config.CHROMA_DB_DIR))


# ── Vectorstore ────────────────────────────────────────────────────────────────

def get_vectorstore() -> Chroma:
    """
    Return a LangChain Chroma vectorstore backed by the persistent ChromaDB client.
    Creates the collection if it does not exist.
    """
    return Chroma(
        collection_name=config.CHROMA_COLLECTION,
        embedding_function=get_embeddings(),
        persist_directory=str(config.CHROMA_DB_DIR),
    )


def get_retriever(k: Optional[int] = None):
    """Return a retriever from the vectorstore with MMR search."""
    vs = get_vectorstore()
    return vs.as_retriever(
        search_type="mmr",
        search_kwargs={"k": k or config.RETRIEVER_K, "fetch_k": 20},
    )


# ── Ingestion ──────────────────────────────────────────────────────────────────

def ingest_documents(docs: List[Document]) -> int:
    """
    Add a list of Document chunks to the ChromaDB collection.
    Returns the number of chunks added.
    """
    if not docs:
        logger.warning("ingest_documents called with empty document list.")
        return 0

    vs = get_vectorstore()
    vs.add_documents(docs)
    count = len(docs)
    logger.info(f"Ingested {count} chunks into '{config.CHROMA_COLLECTION}'.")
    return count


# ── Utilities ──────────────────────────────────────────────────────────────────

def collection_count() -> int:
    """Return the number of chunks currently in the collection."""
    try:
        client = _get_chroma_client()
        col = client.get_or_create_collection(config.CHROMA_COLLECTION)
        return col.count()
    except Exception as e:
        logger.error(f"Error counting collection: {e}")
        return 0


def reset_collection():
    """Delete and recreate the ChromaDB collection (clean slate)."""
    try:
        client = _get_chroma_client()
        client.delete_collection(config.CHROMA_COLLECTION)
        client.create_collection(config.CHROMA_COLLECTION)
        logger.info(f"Collection '{config.CHROMA_COLLECTION}' reset.")
    except Exception as e:
        logger.error(f"Error resetting collection: {e}")
        raise


def similarity_search(query: str, k: int = 5) -> List[Document]:
    """Run a raw similarity search and return top-k Documents."""
    vs = get_vectorstore()
    return vs.similarity_search(query, k=k)
