import sys
sys.path.insert(0, '.')

print("Checking backend imports...")

from src.config import config
print(f"  [OK] config        model={config.CHAT_MODEL}")

from src.log_analyzer import analyze_log, summarize_threats
print("  [OK] log_analyzer")

from src.splitter import split_documents, split_log_documents
print("  [OK] splitter")

from src.loader import load_all_documents
print("  [OK] loader")

from src.vector_db import get_vectorstore, collection_count
print("  [OK] vector_db")

from src.rag_chain import ask, reset_chain
print("  [OK] rag_chain     (LCEL + Gemini)")

from routes.chat_routes import router
print("  [OK] chat_routes")

key_ok = bool(config.GOOGLE_API_KEY and config.GOOGLE_API_KEY != "your-google-api-key-here")
print("")
print("=" * 45)
print("  All imports OK - backend ready!")
print(f"  Chat model  : {config.CHAT_MODEL}")
print(f"  Embed model : {config.EMBEDDING_MODEL}")
print(f"  Google key  : {'SET' if key_ok else 'NOT SET - add to .env!'}")
print("=" * 45)
