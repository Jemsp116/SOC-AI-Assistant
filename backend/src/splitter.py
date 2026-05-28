"""
splitter.py — Text chunking strategies for SOC Assistant.
Uses different strategies for PDFs vs log files.
"""
import logging
from typing import List

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from src.config import config

logger = logging.getLogger(__name__)


def split_documents(docs: List[Document]) -> List[Document]:
    """
    Split PDF / prose documents into overlapping chunks.
    Chunk size: 1000 chars, overlap: 200 chars.
    """
    if not docs:
        return []
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=config.PDF_CHUNK_SIZE,
        chunk_overlap=config.PDF_CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = splitter.split_documents(docs)
    logger.info(f"PDF splitter: {len(docs)} docs → {len(chunks)} chunks")
    return chunks


def split_log_documents(docs: List[Document]) -> List[Document]:
    """
    Split log files into smaller chunks suitable for line-by-line analysis.
    Chunk size: 500 chars, overlap: 50 chars.
    Splits on newlines first to keep log entries intact.
    """
    if not docs:
        return []
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=config.LOG_CHUNK_SIZE,
        chunk_overlap=config.LOG_CHUNK_OVERLAP,
        separators=["\n", " ", ""],
    )
    chunks = splitter.split_documents(docs)
    logger.info(f"Log splitter: {len(docs)} docs → {len(chunks)} chunks")
    return chunks
