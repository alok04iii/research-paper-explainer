import numpy as np


class FAISSVectorStore:
    """
    Manages vector indexing and similarity search using Meta's FAISS library.
    Now supports both plain-string chunks (legacy) and rich metadata-chunk dicts.
    """

    def __init__(self, dimension: int = 384):
        import faiss  # Lazy import — avoids slow startup when FAISS isn't needed
        self.dimension = dimension
        self.index = faiss.IndexFlatL2(self.dimension)
        self.chunks = []  # list of str OR list of metadata dicts

    def build_index(self, embeddings: np.ndarray, chunks: list):
        """
        Resets and rebuilds the FAISS index from the provided embeddings and chunks.
        chunks can be plain strings OR metadata dicts — both are supported.
        """
        import faiss

        if embeddings.size == 0 or len(chunks) == 0:
            self.index = faiss.IndexFlatL2(self.dimension)
            self.chunks = []
            return

        if embeddings.shape[1] != self.dimension:
            raise ValueError(
                f"Embedding dimension mismatch: expected {self.dimension}, "
                f"got {embeddings.shape[1]}"
            )

        if not isinstance(embeddings, np.ndarray) or embeddings.dtype != np.float32:
            embeddings = np.array(embeddings, dtype=np.float32)

        self.index.reset()
        self.index.add(embeddings)
        self.chunks = chunks

    def search(self, query_embedding: np.ndarray, top_k: int = 3) -> list:
        """
        Finds the top_k nearest chunks to the query embedding.

        Each result dict always contains:
            chunk    (str)  - the chunk text
            score    (float)- L2 distance (lower = more similar)
            chunk_id (int)  - index / chunk_id
            metadata (dict) - full metadata if chunk is a dict, else minimal fallback
        """
        if self.index.ntotal == 0:
            return []

        if not isinstance(query_embedding, np.ndarray) or query_embedding.dtype != np.float32:
            query_embedding = np.array(query_embedding, dtype=np.float32)

        k = min(top_k, self.index.ntotal)
        distances, indices = self.index.search(query_embedding, k)

        results = []
        for dist, idx in zip(distances[0], indices[0]):
            if idx == -1 or idx >= len(self.chunks):
                continue

            item = self.chunks[idx]

            if isinstance(item, dict):
                # Rich metadata chunk
                results.append({
                    "chunk":    item.get("text", ""),
                    "score":    float(dist),
                    "chunk_id": item.get("chunk_id", int(idx)),
                    "metadata": item
                })
            else:
                # Plain string chunk (legacy single-paper mode)
                results.append({
                    "chunk":    str(item),
                    "score":    float(dist),
                    "chunk_id": int(idx),
                    "metadata": {}
                })

        return results
