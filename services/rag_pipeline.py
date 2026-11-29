import os
import numpy as np

from services.pdf_processor import load_and_extract_pdf
from services.cleaner import clean_text
from services.chunker import split_paper_into_metadata_chunks
from services.embeddings import generate_embeddings, generate_single_embedding
from services.vector_store import FAISSVectorStore
from services.llm_service import LLMService

SYSTEM_INSTRUCTION = (
    "Answer the question using only the provided context from the uploaded research paper(s). "
    "If the answer is not present in the context, clearly state that the information could "
    "not be found in the provided document(s). Do not invent information."
)


class RAGPipeline:
    """
    Multi-paper RAG orchestrator.

    Maintains a registry of all uploaded papers and a single unified FAISS index
    that spans every paper. Each chunk in the index carries metadata (paper_id,
    file_name, page_number) so answers always include proper source citations.
    """

    def __init__(self):
        self.vector_store  = FAISSVectorStore(dimension=384)
        self.llm_service   = LLMService()
        self.papers        = {}   # { paper_id: { file_name, total_pages, chunks, embeddings, ... } }
        self.all_chunks    = []   # flat list of all metadata chunk dicts across all papers
        self.paper_counter = 0    # increments with each ingested paper

    # ------------------------------------------------------------------
    # Public helpers
    # ------------------------------------------------------------------

    @property
    def is_ready(self) -> bool:
        return len(self.papers) > 0

    def list_papers(self) -> list:
        """Returns a summary list of all currently loaded papers."""
        return [
            {
                "paper_id":    pid,
                "file_name":   info["file_name"],
                "total_pages": info["total_pages"],
                "total_chunks": info["total_chunks"],
            }
            for pid, info in self.papers.items()
        ]

    # ------------------------------------------------------------------
    # Core pipeline methods
    # ------------------------------------------------------------------

    def ingest_paper(self, pdf_path: str) -> dict:
        """
        Loads one PDF, chunks it with metadata, generates embeddings,
        registers the paper, and rebuilds the unified FAISS index.
        """
        # 1. Extract text page-by-page
        extracted = load_and_extract_pdf(pdf_path)

        # 2. Assign a unique paper ID
        self.paper_counter += 1
        paper_id  = f"paper_{self.paper_counter:02d}"
        file_name = extracted["file_name"]

        # 3. Chunk with metadata (page_number, paper_id, file_name, chunk_id, text)
        chunk_size    = int(os.getenv("CHUNK_SIZE",    "500"))
        chunk_overlap = int(os.getenv("CHUNK_OVERLAP", "50"))

        chunks = split_paper_into_metadata_chunks(
            pages        = extracted["pages"],
            paper_id     = paper_id,
            file_name    = file_name,
            chunk_size   = chunk_size,
            chunk_overlap= chunk_overlap,
        )

        # 4. Generate dense embeddings for this paper's chunks
        model_name   = os.getenv("EMBEDDING_MODEL_NAME", "all-MiniLM-L6-v2")
        chunk_texts  = [c["text"] for c in chunks]
        embeddings   = generate_embeddings(chunk_texts, model_name=model_name)

        # 5. Register paper
        self.papers[paper_id] = {
            "paper_id":    paper_id,
            "file_name":   file_name,
            "total_pages": extracted["total_pages"],
            "total_chunks": len(chunks),
            "chunks":      chunks,
            "embeddings":  embeddings,
        }

        # 6. Rebuild the unified index across ALL papers
        self._rebuild_unified_index()

        return {
            "paper_id":           paper_id,
            "file_name":          file_name,
            "total_pages":        extracted["total_pages"],
            "total_chunks":       len(chunks),
            "total_active_papers": len(self.papers),
            "total_vectors":      self.vector_store.index.ntotal,
        }

    def answer_question(self, question: str, top_k: int = 3) -> dict:
        """
        Embeds the question, retrieves the top-k most relevant chunks from the
        unified FAISS index (across all papers), builds a grounded prompt, and
        returns the LLM answer plus source citations.
        """
        if not self.is_ready:
            raise RuntimeError("No papers loaded. Please upload at least one PDF first.")

        model_name = os.getenv("EMBEDDING_MODEL_NAME", "all-MiniLM-L6-v2")

        # 1. Embed the question
        q_emb = generate_single_embedding(question, model_name=model_name)

        # 2. Search the unified FAISS index
        retrieved = self.vector_store.search(q_emb, top_k=top_k)

        # 3. Build the prompt — each context block shows its source
        context_blocks = []
        for r in retrieved:
            meta  = r.get("metadata", {})
            fname = meta.get("file_name", "Unknown")
            page  = meta.get("page_number", "?")
            cid   = meta.get("chunk_id", "?")
            block = (
                f"[Source: {fname} | Page {page} | Chunk #{cid}]\n"
                f"{r['chunk']}"
            )
            context_blocks.append(block)

        context_str = "\n\n---\n\n".join(context_blocks)

        prompt = (
            f"CONTEXT FROM RESEARCH PAPER(S):\n"
            f"=============================\n"
            f"{context_str}\n"
            f"=============================\n\n"
            f"USER QUESTION: {question}\n\n"
            f"INSTRUCTION: Answer strictly using the context above. "
            f"Mention which paper(s) the information comes from."
        )

        # 4. Generate answer
        answer = self.llm_service.generate_answer(prompt, system_instruction=SYSTEM_INSTRUCTION)

        return {
            "question":        question,
            "answer":          answer,
            "retrieved_chunks": retrieved,
            "prompt_used":     prompt,
        }

    def summarize_paper(self, paper_id: str = None) -> str:
        """
        Generates a structured summary for the specified paper_id,
        or the most recently added paper if none is specified.
        """
        if not self.is_ready:
            raise RuntimeError("No papers loaded.")

        # Default to the most recently added paper
        target_pid = paper_id if (paper_id and paper_id in self.papers) else list(self.papers.keys())[-1]
        info   = self.papers[target_pid]
        chunks = info["chunks"]

        sample_size   = min(6, len(chunks))
        step          = max(1, len(chunks) // sample_size)
        sampled_texts = [chunks[i]["text"] for i in range(0, len(chunks), step)][:sample_size]
        summary_ctx   = "\n\n---\n\n".join(sampled_texts)

        summary_prompt = (
            f"CONTEXT FROM: {info['file_name']}\n"
            f"=============================\n"
            f"{summary_ctx}\n"
            f"=============================\n\n"
            f"TASK: Provide a structured summary using this format:\n"
            f"TITLE:\nOBJECTIVE:\nPROBLEM STATEMENT:\n"
            f"METHODOLOGY:\nDATASET & SETUP:\nRESULTS:\nCONCLUSION:\n"
        )

        return self.llm_service.generate_answer(summary_prompt, system_instruction=SYSTEM_INSTRUCTION)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _rebuild_unified_index(self):
        """
        Concatenates all paper embeddings and chunk lists into a single
        unified FAISS index. Called automatically after every ingest.
        """
        self.all_chunks    = []
        embedding_matrices = []

        for info in self.papers.values():
            self.all_chunks.extend(info["chunks"])
            if info["embeddings"].size > 0:
                embedding_matrices.append(info["embeddings"])

        if embedding_matrices:
            unified = np.vstack(embedding_matrices).astype(np.float32)
        else:
            unified = np.empty((0, 384), dtype=np.float32)

        self.vector_store.build_index(unified, self.all_chunks)
