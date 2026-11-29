import re

def clean_text(raw_text: str) -> str:
    """
    Cleans raw extracted PDF text while preserving important semantic information.
    
    Operations:
    1. Fix hyphenated word breaks at line ends (e.g., 'meth-\nodology' -> 'methodology').
    2. Replace excessive internal tabs and multi-spaces with a single space.
    3. Normalize multiple consecutive newlines (3+ newlines -> 2 newlines for paragraph spacing).
    4. Strip leading/trailing whitespaces.
    
    Args:
        raw_text (str): The raw text extracted directly from PyMuPDF.
        
    Returns:
        str: Cleaned, normalized text ready for chunking.
    """
    if not raw_text:
        return ""
        
    # 1. Join hyphenated words split across lines (e.g., "trans-\nformer" -> "transformer")
    cleaned = re.sub(r'(\w+)-\n(\w+)', r'\1\2', raw_text)
    
    # 2. Replace single newlines within sentences with spaces, but keep double newlines (paragraphs)
    # Convert single newlines that are surrounded by text characters into spaces
    cleaned = re.sub(r'(?<!\n)\n(?!\n)', ' ', cleaned)
    
    # 3. Replace multiple horizontal whitespace characters (spaces/tabs) with a single space
    cleaned = re.sub(r'[ \t]+', ' ', cleaned)
    
    # 4. Collapse 3 or more consecutive newlines into double newlines (paragraph boundaries)
    cleaned = re.sub(r'\n{3,}', '\n\n', cleaned)
    
    # 5. Trim leading and trailing whitespace
    return cleaned.strip()

# Quick test demo
if __name__ == "__main__":
    sample_raw = """
    Retrieval-Aug-\nmented Generation (RAG) is a powerful tech-
    nique in NLP.
    
    
    
    It combines vector   similarity  search with  large language models.
    """
    print("RAW TEXT:")
    print(repr(sample_raw))
    print("\nCLEANED TEXT:")
    print(repr(clean_text(sample_raw)))
