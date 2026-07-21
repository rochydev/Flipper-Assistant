"""Configuración central. Todo overrideable por variables de entorno."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("DATA_DIR", BASE_DIR / "data"))
CORPUS_DIR = Path(os.getenv("CORPUS_DIR", DATA_DIR / "corpus"))
INDEX_PATH = Path(os.getenv("INDEX_PATH", DATA_DIR / "index.npz"))
CHUNKS_PATH = Path(os.getenv("CHUNKS_PATH", DATA_DIR / "chunks.json"))

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
EMBED_MODEL = os.getenv("EMBED_MODEL", "bge-m3")
CHAT_MODEL = os.getenv("CHAT_MODEL", "qwen2.5:7b-instruct")
EMBED_DIM = int(os.getenv("EMBED_DIM", "1024"))

# Chunking
MAX_CHUNK_CHARS = int(os.getenv("MAX_CHUNK_CHARS", "1400"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "200"))
MIN_CHUNK_CHARS = int(os.getenv("MIN_CHUNK_CHARS", "120"))

# Retrieval
TOP_K_DENSE = int(os.getenv("TOP_K_DENSE", "20"))
TOP_K_BM25 = int(os.getenv("TOP_K_BM25", "20"))
RRF_K = int(os.getenv("RRF_K", "60"))
TOP_K_FINAL = int(os.getenv("TOP_K_FINAL", "6"))
