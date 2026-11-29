# AI Research Paper Explainer and QA System Using RAG

A standalone Python terminal application that uses Retrieval-Augmented Generation (RAG) to answer questions about any research paper PDF.

## Project Structure
```
c:\Users\alok singh\projekt\research-paper-rag\
├── main.py                 # Terminal application entry point
├── requirements.txt        # Project dependencies
├── .env                    # Environment variables & API keys
├── .env.example            # Environment variables template
├── .gitignore              # Git ignore rules
├── data/
│   └── uploads/            # Uploaded PDF files
└── services/
    ├── __init__.py
    ├── pdf_processor.py    # PDF extraction using PyMuPDF
    ├── chunker.py          # Text chunking logic
    ├── embeddings.py       # Sentence Transformers vector embeddings
    ├── vector_store.py     # FAISS vector similarity search index
    ├── llm_service.py      # LLM API integration
    └── rag_pipeline.py     # Complete RAG orchestrator
```

## Quick Start
1. Navigate to the project directory:
   ```powershell
   cd "c:\Users\alok singh\projekt\research-paper-rag"
   ```
2. Create and activate a virtual environment:
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate
   ```
3. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
4. Run the application:
   ```powershell
   python main.py
   ```
