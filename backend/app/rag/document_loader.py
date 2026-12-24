from pathlib import Path

from fastapi import HTTPException, status


def extract_text_from_file(path: Path, extension: str) -> str:
    """Extract readable text from TXT, PDF, or DOCX files."""
    ext = extension.lower().lstrip(".")
    try:
        if ext == "txt":
            raw = path.read_bytes()
            try:
                return raw.decode("utf-8")
            except UnicodeDecodeError:
                return raw.decode("latin-1", errors="replace")

        if ext == "pdf":
            import pdfplumber

            parts = []
            with pdfplumber.open(str(path)) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text() or ""
                    if page_text.strip():
                        parts.append(page_text.strip())
            return "\n\n".join(parts)

        if ext == "docx":
            from docx import Document

            doc = Document(str(path))
            parts = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
            for table in doc.tables:
                for row in table.rows:
                    cells = [c.text.strip() for c in row.cells if c.text and c.text.strip()]
                    if cells:
                        parts.append(" | ".join(cells))
            return "\n\n".join(parts)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Could not extract readable text from this {ext.upper()} file.",
        )

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=f"Unsupported knowledge base document format: {ext.upper()}.",
    )
