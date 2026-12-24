import re
from typing import List


def split_text_into_chunks(text: str, chunk_size: int = 750, chunk_overlap: int = 120) -> List[str]:
    """Split text into overlapping chunks along paragraph/sentence boundaries where possible."""
    cleaned = re.sub(r"\r\n", "\n", text).strip()
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    if not cleaned:
        return []
    if len(cleaned) <= chunk_size:
        return [cleaned]

    chunks: List[str] = []
    start = 0
    total = len(cleaned)
    while start < total:
        end = min(start + chunk_size, total)
        if end < total:
            # Prefer paragraph or sentence boundary near the end of the chunk
            for sep in ("\n\n", "\n", ". ", " "):
                pos = cleaned.rfind(sep, start + chunk_size // 2, end)
                if pos != -1:
                    end = pos + len(sep)
                    break
        piece = cleaned[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= total:
            break
        start = max(start + 1, end - chunk_overlap)
    return chunks
