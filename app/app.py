"""
============================================================
  College Admission Agent — Flask Application Entry Point
============================================================
"""

import os
import sys
import json
import logging
import traceback
from pathlib import Path
from datetime import datetime

# Force UTF-8 stdout/stderr so Unicode in prompts never crashes the process on Windows.
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

from flask import (
    Flask, render_template, request, jsonify,
    session, redirect, url_for, flash
)
from flask_cors import CORS
from dotenv import load_dotenv
from werkzeug.utils import secure_filename

# ── Load environment variables first ───────────────────────
load_dotenv()

# ── App factory ─────────────────────────────────────────────
app = Flask(__name__, template_folder="templates", static_folder="static")
CORS(app)

# ── Config ──────────────────────────────────────────────────
from config.config import (
    SECRET_KEY, MAX_CONTENT_LENGTH, ALLOWED_EXTENSIONS,
    IBM_API_KEY, WATSONX_PROJECT_ID, WATSONX_URL,
    GRANITE_MODEL_ID, LLM_PARAMS, EMBEDDING_MODEL,
    RETRIEVAL_TOP_K, CHUNK_SIZE, CHUNK_OVERLAP,
    UPLOAD_DIR, VECTOR_DIR, DATA_DIR,
    INSTITUTION, ADMISSION_STATS,
)

app.secret_key          = SECRET_KEY
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# ── Logging ─────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

# ── RAG utilities ────────────────────────────────────────────
from utils.rag_pipeline import (
    load_document, split_documents, get_embeddings,
    build_vectorstore, load_vectorstore,
    get_granite_llm, build_rag_chain, extract_sources,
)

# ── Global state (in-memory for single-worker dev server) ───
_embeddings   = None
_vectorstore  = None
_rag_chain    = None
_chat_history: list = []        # list of {role, content, time, sources}
_uploaded_files: list = []      # list of {name, size, time}


def _init_embeddings():
    global _embeddings
    if _embeddings is None:
        logger.info("Loading embedding model…")
        _embeddings = get_embeddings(EMBEDDING_MODEL)
    return _embeddings


def _init_rag(force_rebuild: bool = False):
    """Initialise or reload the full RAG pipeline."""
    global _vectorstore, _rag_chain

    emb = _init_embeddings()

    if force_rebuild or _vectorstore is None:
        # Try loading existing vector store
        _vectorstore = load_vectorstore(emb, str(VECTOR_DIR))

    if _vectorstore is None:
        logger.warning("No vector store found. Upload documents to enable RAG.")
        return False

    # Initialise LLM & chain
    if not IBM_API_KEY or IBM_API_KEY == "your_ibm_cloud_api_key_here":
        logger.warning("IBM_API_KEY not set — running in demo mode (no LLM).")
        return False

    try:
        llm       = get_granite_llm(IBM_API_KEY, WATSONX_PROJECT_ID,
                                     WATSONX_URL, GRANITE_MODEL_ID, LLM_PARAMS)
        retriever = _vectorstore.as_retriever(
            search_type="similarity",
            search_kwargs={"k": RETRIEVAL_TOP_K},
        )
        _rag_chain = build_rag_chain(llm, retriever)
        logger.info("RAG pipeline ready.")
        return True
    except Exception as exc:
        logger.error("Failed to initialise RAG chain: %s", exc)
        return False


def _demo_answer(question: str) -> dict:
    """Return a canned demo answer when the LLM is not configured."""
    return {
        "answer": (
            "⚠️ **Demo Mode** — IBM API key not configured.\n\n"
            "To enable AI-powered answers:\n"
            "1. Copy `.env.example` to `.env`\n"
            "2. Set `IBM_API_KEY` and `WATSONX_PROJECT_ID`\n"
            "3. Restart the server\n\n"
            f"Your question was: *{question}*\n\n"
            "Please contact admissions@excellence.edu for immediate assistance."
        ),
        "sources": [],
        "mode": "demo",
    }


def _allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


# ═══════════════════════════════════════════════════════════
#  ROUTES — Pages
# ═══════════════════════════════════════════════════════════

@app.route("/")
def index():
    """Landing / home page."""
    return render_template(
        "index.html",
        institution=INSTITUTION,
        stats=ADMISSION_STATS,
    )


@app.route("/dashboard")
def dashboard():
    """Student admission dashboard."""
    return render_template(
        "dashboard.html",
        institution=INSTITUTION,
        stats=ADMISSION_STATS,
        uploaded_files=_uploaded_files,
        chat_history=_chat_history[-10:],
    )


@app.route("/chat")
def chat_page():
    """Dedicated chat interface."""
    return render_template(
        "chat.html",
        institution=INSTITUTION,
        chat_history=_chat_history,
    )


# ═══════════════════════════════════════════════════════════
#  ROUTES — API
# ═══════════════════════════════════════════════════════════

@app.route("/api/chat", methods=["POST"])
def api_chat():
    """
    POST /api/chat
    Body: { "message": "...", "language": "en"|"hi" }
    Returns: { "answer": "...", "sources": [...], "mode": "rag"|"demo" }
    """
    data     = request.get_json(force=True) or {}
    question = (data.get("message") or "").strip()
    language = data.get("language", "en")

    if not question:
        return jsonify({"error": "Empty message"}), 400

    # Language hint injected into question
    if language == "hi":
        question_with_hint = f"[Respond in Hindi] {question}"
    else:
        question_with_hint = question

    # Attempt RAG
    if _rag_chain is not None:
        try:
            result  = _rag_chain.invoke({"question": question_with_hint})
            answer  = result.get("answer", "").strip()
            sources = extract_sources(result.get("source_documents", []))
            mode    = "rag"
        except Exception as exc:
            tb = traceback.format_exc()
            logger.error("RAG chain error: %s\n%s", exc, tb)
            return jsonify({
                "answer": f"Error generating response: {exc}",
                "sources": [],
                "mode": "error",
                "traceback": tb,
            }), 500
    else:
        # Try to initialise if not done yet
        _init_rag()
        if _rag_chain is None:
            resp = _demo_answer(question)
            answer, sources, mode = resp["answer"], resp["sources"], resp["mode"]
        else:
            result  = _rag_chain.invoke({"question": question_with_hint})
            answer  = result.get("answer", "").strip()
            sources = extract_sources(result.get("source_documents", []))
            mode    = "rag"

    # Persist to in-memory history
    _chat_history.append({
        "role": "user",
        "content": question,
        "time": datetime.now().strftime("%H:%M"),
        "sources": [],
    })
    _chat_history.append({
        "role": "assistant",
        "content": answer,
        "time": datetime.now().strftime("%H:%M"),
        "sources": sources,
        "mode": mode,
    })

    return jsonify({"answer": answer, "sources": sources, "mode": mode})


@app.route("/api/upload", methods=["POST"])
def api_upload():
    """
    POST /api/upload  (multipart/form-data)
    Field: files[]
    """
    if "files[]" not in request.files:
        return jsonify({"error": "No files provided"}), 400

    uploaded = []
    failed   = []

    for file in request.files.getlist("files[]"):
        if file.filename == "":
            continue
        if not _allowed_file(file.filename):
            failed.append({"name": file.filename, "reason": "Unsupported type"})
            continue

        fname = secure_filename(file.filename)
        fpath = UPLOAD_DIR / fname
        file.save(str(fpath))

        size_kb = round(fpath.stat().st_size / 1024, 1)
        _uploaded_files.append({
            "name":  fname,
            "size":  f"{size_kb} KB",
            "time":  datetime.now().strftime("%d %b %Y, %H:%M"),
            "path":  str(fpath),
            "status": "processing",
        })

        # Index document
        try:
            emb    = _init_embeddings()
            docs   = load_document(str(fpath))
            chunks = split_documents(docs, CHUNK_SIZE, CHUNK_OVERLAP)
            build_vectorstore(chunks, emb, str(VECTOR_DIR))
            _uploaded_files[-1]["status"] = "indexed"
            uploaded.append(fname)
        except Exception as exc:
            _uploaded_files[-1]["status"] = "error"
            failed.append({"name": fname, "reason": str(exc)})
            logger.error("Indexing failed for %s: %s", fname, exc)

    # Rebuild RAG chain with fresh vector store
    _init_rag(force_rebuild=True)

    return jsonify({
        "uploaded": uploaded,
        "failed":   failed,
        "total_docs": len(_uploaded_files),
    })


@app.route("/api/documents", methods=["GET"])
def api_documents():
    """Return list of uploaded & indexed documents."""
    return jsonify({"documents": _uploaded_files})


@app.route("/api/stats", methods=["GET"])
def api_stats():
    """Return admission statistics for dashboard cards."""
    return jsonify({
        "stats":       ADMISSION_STATS,
        "institution": INSTITUTION,
        "rag_ready":   _rag_chain is not None,
        "doc_count":   len(_uploaded_files),
        "chat_count":  len([m for m in _chat_history if m["role"] == "user"]),
    })


@app.route("/api/history", methods=["GET"])
def api_history():
    """Return conversation history."""
    return jsonify({"history": _chat_history})


@app.route("/api/history/clear", methods=["POST"])
def api_clear_history():
    """Clear conversation history."""
    global _chat_history
    _chat_history = []
    if _rag_chain and hasattr(_rag_chain, "memory"):
        _rag_chain.memory.clear()
    return jsonify({"status": "cleared"})


@app.route("/api/status", methods=["GET"])
def api_status():
    """Health check / pipeline status."""
    return jsonify({
        "status":         "ok",
        "rag_ready":      _rag_chain is not None,
        "vectorstore":    _vectorstore is not None,
        "api_configured": bool(IBM_API_KEY and IBM_API_KEY != "your_ibm_cloud_api_key_here"),
        "doc_count":      len(_uploaded_files),
        "model":          GRANITE_MODEL_ID,
        "timestamp":      datetime.now().isoformat(),
    })


# ── Load existing vector store on startup ──────────────────
with app.app_context():
    try:
        _init_rag()
    except Exception as e:
        logger.warning("Startup RAG init skipped: %s", e)

    # Auto-index any documents already in /data
    existing = list(DATA_DIR.glob("*.pdf")) + list(DATA_DIR.glob("*.txt"))
    if existing and _vectorstore is None:
        logger.info("Auto-indexing %d documents from /data…", len(existing))
        emb = _init_embeddings()
        all_chunks = []
        for fp in existing:
            docs   = load_document(str(fp))
            chunks = split_documents(docs, CHUNK_SIZE, CHUNK_OVERLAP)
            all_chunks.extend(chunks)
            _uploaded_files.append({
                "name":   fp.name,
                "size":   f"{round(fp.stat().st_size/1024,1)} KB",
                "time":   datetime.now().strftime("%d %b %Y, %H:%M"),
                "path":   str(fp),
                "status": "indexed",
            })
        if all_chunks:
            build_vectorstore(all_chunks, emb, str(VECTOR_DIR))
            _init_rag(force_rebuild=True)


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", 5000)),
        debug=os.getenv("FLASK_DEBUG", "True").lower() == "true",
    )
