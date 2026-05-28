"""
rag_chain.py — LangChain RAG chain for SOC Assistant (Google Gemini + LCEL edition).
Uses the modern LangChain 1.x LCEL pipeline with Gemini 2.0 Flash.
"""
import logging
from typing import Dict, Any, List

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough, RunnableLambda

from src.config import config
from src.vector_db import get_retriever

logger = logging.getLogger(__name__)


# ── System Prompt ──────────────────────────────────────────────────────────────

SOC_SYSTEM = """You are an expert AI Cybersecurity SOC (Security Operations Center) Assistant.
Your role is to help security analysts investigate incidents, analyze logs, and follow security procedures.

You have access to:
- Security Operations Procedures (SOPs)
- Incident Response Playbooks
- Linux Security Notes
- System logs (auth, UFW firewall, nginx access logs)

When answering:
1. Prioritize information from the retrieved context (documents/logs).
2. Clearly identify threats, suspicious patterns, or anomalies in logs.
3. Reference specific SOPs or playbooks when applicable.
4. Provide actionable remediation steps.
5. Use structured output: Findings → Analysis → Recommended Actions.
6. If the context doesn't contain enough information, say so — never hallucinate security details.

Retrieved context:
{context}"""

# ── In-memory chat history (per process) ──────────────────────────────────────
_chat_history: List = []
_chain = None


def _format_docs(docs) -> str:
    """Concatenate retrieved documents into a single context string."""
    return "\n\n---\n\n".join(
        f"[Source: {doc.metadata.get('file_name', 'unknown')}]\n{doc.page_content}"
        for doc in docs
    )


def _build_chain():
    """Build the LCEL RAG chain with Gemini 2.0 Flash."""
    if not config.GOOGLE_API_KEY:
        raise ValueError(
            "GOOGLE_API_KEY is not set. "
            "Add it to backend/.env — get a free key at https://aistudio.google.com/app/apikey"
        )

    llm = ChatGoogleGenerativeAI(
        model=config.CHAT_MODEL,
        temperature=0.1,
        google_api_key=config.GOOGLE_API_KEY,
    )

    prompt = ChatPromptTemplate.from_messages([
        ("system", SOC_SYSTEM),
        MessagesPlaceholder(variable_name="history"),
        ("human", "{question}"),
    ])

    retriever = get_retriever()

    # LCEL chain: retrieve → format → prompt → LLM → parse
    chain = (
        RunnablePassthrough.assign(
            context=RunnableLambda(lambda x: _format_docs(retriever.invoke(x["question"]))),
            history=RunnableLambda(lambda _: _chat_history[-20:]),  # last 10 turns
        )
        | prompt
        | llm
        | StrOutputParser()
    )

    logger.info(f"LCEL RAG chain built with Gemini model: {config.CHAT_MODEL}")
    return chain, retriever


def get_chain():
    """Return the singleton LCEL chain."""
    global _chain
    if _chain is None:
        _chain = _build_chain()
    return _chain


def reset_chain():
    """Reset the chain and conversation history."""
    global _chain, _chat_history
    _chain = None
    _chat_history = []
    logger.info("RAG chain and history reset.")


def ask(question: str) -> Dict[str, Any]:
    """
    Ask a question to the SOC RAG chain.
    Returns a dict with 'answer' and 'sources'.
    """
    chain, retriever = get_chain()

    # Retrieve source docs separately so we can return them
    source_docs = retriever.invoke(question)

    # Run the chain
    answer = chain.invoke({"question": question})

    # Update conversation history
    _chat_history.append(HumanMessage(content=question))
    _chat_history.append(AIMessage(content=answer))

    sources = [
        {
            "file_name": doc.metadata.get("file_name", "unknown"),
            "source_type": doc.metadata.get("source_type", "unknown"),
            "page": doc.metadata.get("page", None),
            "snippet": doc.page_content[:200],
        }
        for doc in source_docs
    ]

    return {"answer": answer, "sources": sources}
