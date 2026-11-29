from services.cleaner import clean_text


def split_text_into_chunks(text: str, chunk_size: int = 500, chunk_overlap: int = 50) -> list:
    """
    Splits a continuous text string into overlapping chunks using a sliding window.
    (Original function — unchanged, kept for backward compatibility.)

    Args:
        text (str): Cleaned full text of the research paper.
        chunk_size (int): Character size of each chunk (default: 500).
        chunk_overlap (int): Number of overlapping characters between adjacent chunks (default: 50).

    Returns:
        list of str: List of text chunks.
    """
    if not text:
        return []

    if chunk_size <= 0:
        raise ValueError("chunk_size must be a positive integer.")

    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be smaller than chunk_size.")

    chunks = []
    start = 0
    text_length = len(text)
    step = chunk_size - chunk_overlap

    while start < text_length:
        end = start + chunk_size
        chunk = text[start:end]
        chunks.append(chunk)
        start += step

    return chunks


def split_paper_into_metadata_chunks(
    pages: list,
    paper_id: str,
    file_name: str,
    chunk_size: int = 500,
    chunk_overlap: int = 50
) -> list:
    """
    NEW: Splits a paper's pages into chunks, each carrying source metadata.

    Every chunk produced looks like:
        {
            "chunk_id":    1,
            "paper_id":    "paper_01",
            "file_name":   "attention_paper.pdf",
            "page_number": 3,
            "text":        "...chunk text..."
        }

    Args:
        pages (list): List of page dicts from pdf_processor: [{"page_number": 1, "text": "..."}, ...]
        paper_id (str): Unique paper identifier, e.g. "paper_01".
        file_name (str): Original PDF filename.
        chunk_size (int): Character size of each chunk.
        chunk_overlap (int): Overlap between adjacent chunks.

    Returns:
        list of dict: List of metadata chunk objects.
    """
    metadata_chunks = []
    global_chunk_id = 1

    for page in pages:
        page_num = page["page_number"]
        cleaned_page_text = clean_text(page["text"])

        if not cleaned_page_text:
            continue

        # Split this page's text into sliding-window chunks
        page_chunks = split_text_into_chunks(
            cleaned_page_text,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap
        )

        for chunk_text in page_chunks:
            if chunk_text.strip():
                metadata_chunks.append({
                    "chunk_id":    global_chunk_id,
                    "paper_id":    paper_id,
                    "file_name":   file_name,
                    "page_number": page_num,
                    "text":        chunk_text
                })
                global_chunk_id += 1

    return metadata_chunks
