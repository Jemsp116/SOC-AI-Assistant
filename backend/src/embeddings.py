"""
embeddings.py — Google Gemini embeddings wrapper for SOC Assistant.
Uses langchain-google-genai with text-embedding-004 model.
"""
import logging
from functools import lru_cache

from langchain_google_genai import GoogleGenerativeAIEmbeddings

from src.config import config

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def get_embeddings() -> GoogleGenerativeAIEmbeddings:
    """
    Return a cached GoogleGenerativeAIEmbeddings instance.
    Model: models/text-embedding-004 (1536-dim, best for retrieval tasks).
    LRU cache ensures only one instance is created per process.
    """
    if not config.GOOGLE_API_KEY:
        raise ValueError(
            "GOOGLE_API_KEY is not set. "
            "Get your key at https://aistudio.google.com/app/apikey "
            "and add it to backend/.env"
        )

    logger.info(f"Initialising Gemini embeddings model: {config.EMBEDDING_MODEL}")
    return GoogleGenerativeAIEmbeddings(
        model=config.EMBEDDING_MODEL,
        google_api_key=config.GOOGLE_API_KEY,
    )
