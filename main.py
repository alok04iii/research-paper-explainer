import os
import sys
from services.rag_pipeline import RAGPipeline


def upload_papers(pipeline: RAGPipeline):
    """
    Prompts the user to upload one or more research papers.
    After each upload, asks: "Do you want to add more papers? (y/n)"
    """
    print("\n" + "=" * 60)
    print("          UPLOAD YOUR RESEARCH PAPER(S)")
    print("=" * 60)
    print("Tip: Hold Shift + Right-click your PDF → 'Copy as path', then paste here.\n")

    while True:
        pdf_path = input("Enter PDF path:\n> ").strip()

        if not pdf_path:
            print("[!] No path entered. Please try again.\n")
            continue

        if pdf_path.lower() == "exit":
            print("Exiting. Goodbye!")
            sys.exit(0)

        print("\nProcessing paper...\n")
        try:
            info = pipeline.ingest_paper(pdf_path)
            print(f"  [OK] Loaded     : {info['file_name']}  (ID: {info['paper_id']})")
            print(f"  [OK] Pages      : {info['total_pages']}")
            print(f"  [OK] Chunks     : {info['total_chunks']}")
            print(f"  [OK] FAISS Index: {info['total_vectors']} vectors "
                  f"across {info['total_active_papers']} paper(s)")
        except Exception as e:
            print(f"  [X] Error: {e}")
            print("  Please try again with a valid PDF path.\n")
            continue

        # Ask whether to add another paper
        print()
        more = input("Do you want to add more papers? (y/n):\n> ").strip().lower()
        print()

        if more != "y":
            break   # Done uploading — move to Q&A

    # Show a summary of everything that was loaded
    papers = pipeline.list_papers()
    print("=" * 60)
    print(f"  {len(papers)} paper(s) loaded and ready:")
    for p in papers:
        print(f"    • [{p['paper_id']}] {p['file_name']}  ({p['total_pages']} pages)")
    print("=" * 60)


def qa_loop(pipeline: RAGPipeline):
    """
    Interactive Q&A loop. Runs until the user types 'exit'.
    Supports 'summarize' to summarize the most recent paper.
    """
    top_k = int(os.getenv("TOP_K", "3"))
    papers = pipeline.list_papers()

    print("\nYou can now ask questions across all uploaded papers.")
    print("Commands:  'summarize' — summarize a paper  |  'papers' — list papers  |  'exit' — quit\n")

    while True:
        question = input("Ask a question:\n> ").strip()

        if not question:
            continue

        if question.lower() == "exit":
            print("\nThank you for using AI Research Paper Explainer. Goodbye!")
            break

        # List papers
        if question.lower() == "papers":
            papers = pipeline.list_papers()
            print()
            for p in papers:
                print(f"  • [{p['paper_id']}] {p['file_name']}  "
                      f"({p['total_pages']} pages, {p['total_chunks']} chunks)")
            print()
            continue

        # Summarize
        if question.lower() == "summarize":
            papers = pipeline.list_papers()
            if len(papers) == 1:
                pid = papers[0]["paper_id"]
            else:
                print("\nWhich paper do you want to summarize?")
                for p in papers:
                    print(f"  {p['paper_id']}: {p['file_name']}")
                pid = input("\nEnter paper ID (e.g. paper_01):\n> ").strip()

            print("\nGenerating summary...\n")
            summary = pipeline.summarize_paper(paper_id=pid)
            print("=" * 50)
            print("SUMMARY")
            print("=" * 50)
            print(summary)
            print("=" * 50 + "\n")
            continue

        # Regular question
        print("\nSearching & generating answer...\n")
        try:
            res = pipeline.answer_question(question, top_k=top_k)
        except Exception as e:
            print(f"[X] Error: {e}\n")
            continue

        print("=" * 50)
        print("ANSWER:")
        print("=" * 50)
        print(res["answer"])
        print("=" * 50)

        print("\n[SOURCES]:")
        for i, chunk in enumerate(res["retrieved_chunks"], 1):
            meta    = chunk.get("metadata", {})
            fname   = meta.get("file_name",   "?")
            page    = meta.get("page_number", "?")
            cid     = meta.get("chunk_id",    "?")
            score   = chunk.get("score", 0)
            snippet = chunk["chunk"].strip()[:100].replace("\n", " ")
            print(f"  {i}. {fname}  |  Page {page}  |  Chunk #{cid}  |  Score: {score:.4f}")
            print(f"     \"{snippet}...\"")
        print()


def main():
    print("=" * 60)
    print("     AI RESEARCH PAPER EXPLAINER  —  Multi-Paper RAG")
    print("=" * 60)

    pipeline = RAGPipeline()

    # Phase 1: Upload one or more papers
    upload_papers(pipeline)

    # Phase 2: Interactive Q&A
    qa_loop(pipeline)


if __name__ == "__main__":
    main()
