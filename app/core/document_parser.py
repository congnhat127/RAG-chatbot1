import re
from pathlib import Path
from pypdf import PdfReader

def parse_file(file_path: Path) -> str:
    """
    Parses a file based on its extension and returns the plain text content.
    Supports .txt, .md, and .pdf files.
    """
    suffix = file_path.suffix.lower()
    
    if suffix in [".txt", ".md"]:
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()
            
    elif suffix == ".pdf":
        text = []
        reader = PdfReader(file_path)
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text.append(page_text)
        return "\n\n".join(text)
        
    else:
        raise ValueError(f"Unsupported file format: {suffix}")

def chunk_text(text: str, chunk_size: int = 500, chunk_overlap: int = 50) -> list[str]:
    """
    Splits text into chunks of maximum `chunk_size` characters,
    with `chunk_overlap` overlap between adjacent chunks.
    Maintains sentence boundaries where possible.
    """
    if not text or not text.strip():
        return []
        
    # Split text by common paragraph and sentence boundaries
    # We use regex to split, keeping the split delimiters
    raw_segments = re.split(r'(\n\n|\n|\. |\? |\! )', text)
    
    # Reassemble segments to keep delimiters at the end of text parts
    segments = []
    current_segment = ""
    
    for item in raw_segments:
        if not item:
            continue
        if item in ["\n\n", "\n", ". ", "? ", "! "]:
            current_segment += item
            segments.append(current_segment)
            current_segment = ""
        else:
            if current_segment:
                segments.append(current_segment)
            current_segment = item
            
    if current_segment:
        segments.append(current_segment)
        
    chunks = []
    current_chunk = ""
    
    for seg in segments:
        seg_strip = seg.strip()
        if not seg_strip:
            continue
            
        # If adding this segment makes the chunk too large, save the current chunk
        if len(current_chunk) + len(seg) > chunk_size:
            if current_chunk:
                chunks.append(current_chunk.strip())
            
            # Start new chunk with overlap
            # To preserve overlap, we take the last characters of the current chunk
            if len(current_chunk) > chunk_overlap:
                overlap_text = current_chunk[-chunk_overlap:]
                current_chunk = overlap_text + " " + seg
            else:
                current_chunk = seg
        else:
            if current_chunk:
                current_chunk += " " + seg
            else:
                current_chunk = seg
                
    if current_chunk:
        chunks.append(current_chunk.strip())
        
    return chunks
