import os
import fitz  # PyMuPDF


def load_and_extract_pdf(pdf_path: str) -> dict:
    """
    Loads a PDF file from the given path, validates it, and extracts text page by page.
    Handles relative paths intelligently regardless of current terminal working directory.

    Returns a dict with:
        file_name    (str)  - basename of the PDF file
        total_pages  (int)  - number of pages
        raw_text     (str)  - full concatenated text (kept for backward compatibility)
        page_texts   (list) - list of raw page strings (kept for backward compatibility)
        pages        (list) - NEW: list of {"page_number": int, "text": str} objects
        resolved_path(str)  - absolute path that was actually opened
    """
    # 1. Strip surrounding quotes and whitespace that users sometimes paste
    clean_path = pdf_path.strip().strip('"').strip("'")

    # 2. Resolve relative paths
    resolved_path = clean_path
    if not os.path.isabs(clean_path):
        if os.path.exists(clean_path):
            resolved_path = os.path.abspath(clean_path)
        else:
            project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
            alt_path = os.path.join(project_root, clean_path)
            if os.path.exists(alt_path):
                resolved_path = alt_path

    # 3. Validate the file exists and is a PDF
    if not os.path.exists(resolved_path):
        raise FileNotFoundError(
            f"File not found: '{clean_path}'\n"
            f"Checked absolute path: '{os.path.abspath(resolved_path)}'\n"
            f"Tip: Hold Shift + Right-click the PDF → 'Copy as path', then paste here."
        )

    if not resolved_path.lower().endswith(".pdf"):
        raise ValueError("Provided file is not a PDF document (.pdf extension required).")

    try:
        doc = fitz.open(resolved_path)
        total_pages = len(doc)

        if total_pages == 0:
            raise ValueError("The PDF file contains 0 pages (empty document).")

        page_objects = []   # NEW: rich per-page objects
        raw_text_pieces = []

        for page_num in range(total_pages):
            page = doc.load_page(page_num)
            text = page.get_text("text")
            page_text = text.strip() if text else ""

            # Build the new per-page metadata object (1-based page numbering)
            page_objects.append({
                "page_number": page_num + 1,
                "text": page_text
            })

            if page_text:
                raw_text_pieces.append(page_text)

        full_raw_text = "\n".join(raw_text_pieces).strip()

        if not full_raw_text:
            raise ValueError(
                "No extractable text found in the PDF. "
                "This paper might be a scanned image PDF (OCR required)."
            )

        return {
            "file_name":     os.path.basename(resolved_path),
            "total_pages":   total_pages,
            "raw_text":      full_raw_text,                          # backward-compatible
            "page_texts":    [p["text"] for p in page_objects],      # backward-compatible
            "pages":         page_objects,                           # NEW — used by chunker
            "resolved_path": resolved_path
        }

    except fitz.FileDataError as e:
        raise ValueError(f"Failed to parse PDF file. Details: {e}")
    except Exception as e:
        raise Exception(f"Unexpected error during PDF extraction: {e}")
