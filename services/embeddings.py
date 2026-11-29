import os
import time
import numpy as np

# Suppress HuggingFace Hub telemetry and rate limit warnings
os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
os.environ["TRANSFORMERS_VERBOSITY"] = "error"

_EMBEDDING_MODEL = None

def get_embedding_model(model_name: str = "all-MiniLM-L6-v2"):
    """
    Loads and caches the SentenceTransformer embedding model lazily with automatic retry logic.
    """
    global _EMBEDDING_MODEL
    if _EMBEDDING_MODEL is None:
        print(f"\n[INFO] Loading Heavy Neural Model '{model_name}' into memory...")
        start_time = time.time()
        
        # LAZY IMPORT: Only import heavy PyTorch / SentenceTransformer libraries when needed
        from sentence_transformers import SentenceTransformer
        
        max_retries = 3
        for attempt in range(1, max_retries + 1):
            try:
                _EMBEDDING_MODEL = SentenceTransformer(model_name)
                load_duration = time.time() - start_time
                print(f"[INFO] Embedding Model loaded in {load_duration:.2f} seconds!")
                break
            except Exception as e:
                print(f"[WARNING] Attempt {attempt}/{max_retries} to load embedding model failed: {e}")
                if attempt == max_retries:
                    raise RuntimeError(
                        f"Failed to load embedding model '{model_name}'. Check internet connection."
                    )
                time.sleep(2)
                
    return _EMBEDDING_MODEL

def generate_embeddings(chunks: list, model_name: str = "all-MiniLM-L6-v2") -> np.ndarray:
    if not chunks:
        return np.empty((0, 384), dtype=np.float32)
        
    model = get_embedding_model(model_name)
    embeddings = model.encode(chunks, convert_to_numpy=True, show_progress_bar=False)
    return np.array(embeddings, dtype=np.float32)

def generate_single_embedding(text: str, model_name: str = "all-MiniLM-L6-v2") -> np.ndarray:
    model = get_embedding_model(model_name)
    embedding = model.encode([text], convert_to_numpy=True)
    return np.array(embedding, dtype=np.float32)
