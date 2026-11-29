import fitz

def create_sample_pdf(filename="data/uploads/sample_paper.pdf"):
    doc = fitz.open()
    
    # Page 1: Abstract & Introduction
    page1 = doc.new_page()
    text_page1 = """
    AI and Retrieval-Augmented Generation in Modern NLP
    Author: Dr. Alex Mercer, Department of Computer Science
    
    ABSTRACT
    Large Language Models (LLMs) suffer from hallucinations and knowledge cutoff limitations. 
    Retrieval-Augmented Generation (RAG) mitigates these challenges by integrating non-parametric 
    external memory via vector similarity search. In this paper, we demonstrate how FAISS vector indexing 
    combined with lightweight embedding models (all-MiniLM-L6-v2) provides high accuracy for document question answering.

    1. INTRODUCTION
    Natural Language Processing (NLP) has evolved rapidly. Standard generative models often produce 
    convincing but incorrect answers. RAG addresses this by retrieving relevant text chunks from a corpus 
    before invoking the language model.
    """
    page1.insert_text((50, 50), text_page1, fontsize=11)
    
    # Page 2: Methodology & Dataset
    page2 = doc.new_page()
    text_page2 = """
    2. METHODOLOGY
    Our architecture consists of three core components:
    - Text Processing: PDF text extraction using PyMuPDF and chunking with 500-character windows and 50-character overlap.
    - Dense Retrieval: Embeddings generated via Sentence Transformers (all-MiniLM-L6-v2) indexed into FAISS CPU.
    - Generation: Prompt assembly combining Top-K retrieved contexts with user queries.

    3. DATASET AND EXPERIMENTAL SETUP
    We evaluated our pipeline on a benchmark of 500 scientific PDFs across AI and Physics. 
    The evaluation dataset includes 2,500 domain-specific questions.
    
    4. RESULTS
    The proposed RAG model achieved an 94.2% retrieval accuracy for top-3 chunks, significantly outperforming keyword search.
    
    5. CONCLUSION
    Retrieval-Augmented Generation provides an efficient, cost-effective method to ground LLMs in specific domain documents.
    """
    page2.insert_text((50, 50), text_page2, fontsize=11)
    
    doc.save(filename)
    print(f"Sample PDF created successfully at: {filename}")

if __name__ == "__main__":
    create_sample_pdf()
