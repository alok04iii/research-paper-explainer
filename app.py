"""
app.py — Flask web server for the Research Paper RAG system.

This file wraps the existing RAG pipeline in a web API so a browser can
interact with it. The RAG pipeline instance lives in memory for the lifetime
of the server process, so embeddings are only generated once per upload.

Routes:
    GET  /             — Serves the main HTML page
    POST /api/upload   — Receives a PDF, ingests it into the RAG pipeline
    POST /api/ask      — Answers a question using the loaded RAG pipeline
    POST /api/reset    — Clears all loaded papers and resets the pipeline
    GET  /api/status   — Returns current pipeline status (papers loaded, etc.)
"""

import os
import uuid
import traceback

from flask import Flask, request, jsonify, render_template
from werkzeug.utils import secure_filename
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Import the existing RAG pipeline — no changes made to it
from services.rag_pipeline import RAGPipeline

# ---------------------------------------------------------------------------
# Flask app setup
# ---------------------------------------------------------------------------

app = Flask(__name__)

# Max upload size: 50 MB (adjust if needed)
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024

# Directory where uploaded PDFs are saved (existing folder)
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "data", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Only PDF files are allowed
ALLOWED_EXTENSIONS = {"pdf"}

# ---------------------------------------------------------------------------
# Global RAG pipeline instance
# Keeps the FAISS index and paper registry in memory between requests.
# ---------------------------------------------------------------------------

pipeline = RAGPipeline()


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def allowed_file(filename: str) -> bool:
    """Returns True if the uploaded file has a .pdf extension."""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def format_sources(retrieved_chunks: list) -> list:
    """
    Converts raw retrieved chunk dicts into clean source citation objects
    that are safe to send to the frontend as JSON.
    """
    sources = []
    for chunk in retrieved_chunks:
        meta = chunk.get("metadata", {})
        sources.append({
            "file_name":   meta.get("file_name",   "Unknown"),
            "paper_id":    meta.get("paper_id",    ""),
            "page_number": meta.get("page_number", "?"),
            "chunk_id":    meta.get("chunk_id",    "?"),
            "score":       round(chunk.get("score", 0), 4),
            "snippet":     chunk.get("chunk", "")[:200].replace("\n", " ").strip()
        })
    return sources


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    """Serves the main single-page web application."""
    return render_template("index.html")


@app.route("/api/status", methods=["GET"])
def status():
    """
    Returns the current state of the RAG pipeline.
    The frontend polls this on load to restore UI state if the server
    was already running with papers loaded.
    """
    papers = pipeline.list_papers()
    return jsonify({
        "ready":        pipeline.is_ready,
        "paper_count":  len(papers),
        "papers":       papers,
        "total_vectors": pipeline.vector_store.index.ntotal if pipeline.is_ready else 0
    })


@app.route("/api/upload", methods=["POST"])
def upload_paper():
    """
    Receives a PDF file from the browser, saves it, and ingests it into
    the RAG pipeline (extract → chunk → embed → index).

    Expects: multipart/form-data with field name "pdf_file"
    Returns: JSON with ingestion result or an error message
    """
    # 1. Validate that a file was actually sent
    if "pdf_file" not in request.files:
        return jsonify({"error": "No file received. Please select a PDF file."}), 400

    file = request.files["pdf_file"]

    if file.filename == "":
        return jsonify({"error": "No file selected. Please choose a PDF file."}), 400

    if not allowed_file(file.filename):
        return jsonify({"error": "Invalid file type. Only PDF files are supported."}), 400

    # 2. Save the file with a sanitised, unique filename to avoid collisions
    original_name  = secure_filename(file.filename)
    unique_name    = f"{uuid.uuid4().hex}_{original_name}"
    save_path      = os.path.join(UPLOAD_FOLDER, unique_name)
    file.save(save_path)

    file_size_kb = round(os.path.getsize(save_path) / 1024, 1)

    # 3. Ingest into the RAG pipeline using the existing implementation
    try:
        result = pipeline.ingest_paper(save_path)
    except FileNotFoundError as e:
        os.remove(save_path)
        return jsonify({"error": f"File error: {str(e)}"}), 400
    except ValueError as e:
        os.remove(save_path)
        return jsonify({"error": str(e)}), 422
    except Exception as e:
        os.remove(save_path)
        # Log full traceback server-side; return a safe message to the browser
        traceback.print_exc()
        return jsonify({"error": "Failed to process the PDF. Please try a different file."}), 500

    # 4. Return a clean success response
    return jsonify({
        "success":      True,
        "paper_id":     result["paper_id"],
        "file_name":    result["file_name"],
        "original_name": original_name,
        "file_size_kb": file_size_kb,
        "total_pages":  result["total_pages"],
        "total_chunks": result["total_chunks"],
        "total_papers": result["total_active_papers"],
        "total_vectors": result["total_vectors"],
        "message":      f"Successfully processed '{original_name}'"
    }), 200


@app.route("/api/ask", methods=["POST"])
def ask_question():
    """
    Accepts a question (and optional paper filter) from the browser,
    runs the RAG pipeline, and returns the answer with source citations.

    Expects JSON body:
        { "question": "...", "top_k": 3 }
    Returns JSON:
        { "answer": "...", "sources": [...] }
    """
    if not pipeline.is_ready:
        return jsonify({"error": "No research paper loaded. Please upload a PDF first."}), 400

    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Invalid request. Expected JSON body."}), 400

    question = data.get("question", "").strip()
    if not question:
        return jsonify({"error": "Question cannot be empty."}), 400

    top_k = int(data.get("top_k", os.getenv("TOP_K", "3")))

    try:
        result = pipeline.answer_question(question, top_k=top_k)
    except RuntimeError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": "Failed to generate an answer. Please try again."}), 500

    return jsonify({
        "success":  True,
        "question": question,
        "answer":   result["answer"],
        "sources":  format_sources(result["retrieved_chunks"])
    }), 200


@app.route("/api/reset", methods=["POST"])
def reset_pipeline():
    """
    Clears all loaded papers and resets the RAG pipeline.
    Called when the user wants to start fresh with a new document.
    """
    global pipeline
    pipeline = RAGPipeline()
    return jsonify({"success": True, "message": "Pipeline reset. All papers cleared."}), 200


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("=" * 55)
    print("  Research Paper RAG — Web Application")
    print("  Running at: http://127.0.0.1:5000")
    print("=" * 55)
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=False, host="0.0.0.0", port=port)