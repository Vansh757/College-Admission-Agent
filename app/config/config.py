"""
============================================================
  College Admission Agent — Central Configuration
============================================================
All tuneable parameters are read from environment variables
(loaded from .env via python-dotenv in app.py).
"""

import os
from pathlib import Path

# ── Base paths ──────────────────────────────────────────────
BASE_DIR   = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "uploads"
VECTOR_DIR = Path(os.getenv("CHROMA_PERSIST_DIR", "app/vectorstore"))
DATA_DIR   = BASE_DIR / "data"

# ── IBM watsonx.ai ──────────────────────────────────────────
IBM_API_KEY        = os.getenv("IBM_API_KEY", "")
WATSONX_PROJECT_ID = os.getenv("WATSONX_PROJECT_ID", "")
WATSONX_URL        = os.getenv("WATSONX_URL", "https://us-south.ml.cloud.ibm.com")

# Granite model identifier on watsonx.ai
GRANITE_MODEL_ID = "ibm/granite-3-1-8b-base"

# LLM generation parameters
LLM_PARAMS = {
    "decoding_method": "greedy",
    "max_new_tokens":  1024,
    "min_new_tokens":  10,
    "temperature":     0.7,
    "top_k":           50,
    "top_p":           0.95,
    "repetition_penalty": 1.1,
}

# ── Embedding & retrieval ───────────────────────────────────
EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
)
RETRIEVAL_TOP_K = int(os.getenv("RETRIEVAL_TOP_K", 5))
CHUNK_SIZE      = int(os.getenv("CHUNK_SIZE", 1000))
CHUNK_OVERLAP   = int(os.getenv("CHUNK_OVERLAP", 200))

# ── Flask ───────────────────────────────────────────────────
SECRET_KEY        = os.getenv("FLASK_SECRET_KEY", "dev-secret-key")
MAX_CONTENT_LENGTH = int(os.getenv("MAX_UPLOAD_SIZE_MB", 50)) * 1024 * 1024
ALLOWED_EXTENSIONS = set(
    os.getenv("ALLOWED_EXTENSIONS", "pdf,txt,docx").split(",")
)

# ── Institution profile (shown in the UI) ──────────────────
INSTITUTION = {
    "name":      "Excellence University",
    "short":     "EU",
    "tagline":   "Shaping Futures, Building Leaders",
    "email":     "admissions@excellence.edu",
    "phone":     "+91-1234-567890",
    "website":   "https://www.excellence.edu",
    "address":   "123, Knowledge Park, Tech City — 560001",
    "logo_text": "EU",
}

# ── Admission statistics (dashboard cards) ─────────────────
ADMISSION_STATS = {
    "total_seats":   2400,
    "applications":  18750,
    "acceptance_rate": "12.8%",
    "scholarships":  320,
    "programs":      48,
    "avg_package":   "₹8.4 LPA",
}
