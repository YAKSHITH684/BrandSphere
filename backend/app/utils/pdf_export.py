"""Minimal pure-Python multi-page PDF exporter (no native binary dependencies)."""

import textwrap
from typing import List, Tuple

PAGE_WIDTH = 612   # Letter width in points
PAGE_HEIGHT = 792  # Letter height in points
MARGIN_X = 54
MARGIN_TOP = 60
MARGIN_BOTTOM = 54


def _escape_pdf_text(text: str) -> str:
    # Transliterate common non-ASCII characters to safe WinAnsi/ASCII equivalents
    replacements = {
        "\u2014": "--",
        "\u2013": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2022": "*",
        "\u2026": "...",
        "\u00a0": " ",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    safe = text.encode("latin-1", errors="replace").decode("latin-1")
    return safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _markdown_to_lines(markdown: str) -> List[Tuple[str, str]]:
    """Return list of (style, text) tuples suitable for simple PDF layout."""
    out: List[Tuple[str, str]] = []
    for raw_line in markdown.replace("\r\n", "\n").split("\n"):
        line = raw_line.rstrip()
        if not line.strip():
            out.append(("blank", ""))
            continue
        if line.startswith("# "):
            out.append(("h1", line[2:].strip()))
        elif line.startswith("## "):
            out.append(("h2", line[3:].strip()))
        elif line.startswith("### "):
            out.append(("h3", line[4:].strip()))
        elif line.startswith(("- ", "* ")):
            out.append(("bullet", f"* {line[2:].strip()}"))
        else:
            out.append(("body", line.replace("**", "")))
    return out


def build_pdf_bytes(title: str, subtitle: str, markdown_body: str, sources: List[str] | None = None) -> bytes:
    """Render a clean multi-page PDF document from markdown-style text."""
    entries: List[Tuple[str, str]] = [("title", title)]
    if subtitle:
        entries.append(("subtitle", subtitle))
    entries.append(("rule", ""))
    entries.extend(_markdown_to_lines(markdown_body))

    if sources:
        entries.append(("blank", ""))
        entries.append(("h2", "Sources & Provenance"))
        for src in sources:
            entries.append(("bullet", f"* {src}"))

    # Layout into pages
    pages: List[List[Tuple[str, float, str, int]]] = []  # (font, size, text, y)
    current: List[Tuple[str, float, str, int]] = []
    y = PAGE_HEIGHT - MARGIN_TOP

    def ensure_space(needed: int) -> None:
        nonlocal y, current
        if y - needed < MARGIN_BOTTOM:
            pages.append(current)
            current = []
            y = PAGE_HEIGHT - MARGIN_TOP

    for style, text in entries:
        if style == "blank":
            y -= 8
            ensure_space(12)
            continue
        if style == "rule":
            ensure_space(14)
            current.append(("F1", 9, "_" * 86, y))
            y -= 18
            continue
        if style == "title":
            for w in textwrap.wrap(text, width=48) or [""]:
                ensure_space(26)
                current.append(("F2", 18, w, y))
                y -= 24
            continue
        if style == "subtitle":
            for w in textwrap.wrap(text, width=82) or [""]:
                ensure_space(14)
                current.append(("F1", 9.5, w, y))
                y -= 14
            continue
        if style == "h1":
            y -= 8
            for w in textwrap.wrap(text, width=56) or [""]:
                ensure_space(20)
                current.append(("F2", 14, w, y))
                y -= 19
            continue
        if style == "h2":
            y -= 6
            for w in textwrap.wrap(text, width=66) or [""]:
                ensure_space(18)
                current.append(("F2", 12, w, y))
                y -= 17
            continue
        if style == "h3":
            y -= 4
            for w in textwrap.wrap(text, width=74) or [""]:
                ensure_space(16)
                current.append(("F2", 10.5, w, y))
                y -= 15
            continue
        if style == "bullet":
            for idx, w in enumerate(textwrap.wrap(text, width=80) or [""]):
                ensure_space(14)
                prefix = "" if idx == 0 else "  "
                current.append(("F1", 10, f"{prefix}{w}", y))
                y -= 14
            continue
        # body
        for w in textwrap.wrap(text, width=84) or [""]:
            ensure_space(14)
            current.append(("F1", 10, w, y))
            y -= 14

    if current or not pages:
        pages.append(current)

    # Assemble PDF objects
    objects: List[bytes] = []

    def add_obj(body: bytes) -> int:
        objects.append(body)
        return len(objects)

    font_regular_id = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    font_bold_id = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>")

    page_ids: List[int] = []
    pages_root_placeholder_id = add_obj(b"")  # updated after page creation

    total_pages = len(pages)
    for page_idx, items in enumerate(pages, start=1):
        lines = ["BT"]
        for font_key, size, line_text, py in items:
            escaped = _escape_pdf_text(line_text)
            lines.append(f"/{font_key} {size} Tf")
            lines.append(f"1 0 0 1 {MARGIN_X} {py} Tm")
            lines.append(f"({escaped}) Tj")
        # Footer
        footer = f"BrandSphere Report  |  Page {page_idx} of {total_pages}  |  Draft / Review before external use"
        lines.append("/F1 8 Tf")
        lines.append(f"1 0 0 1 {MARGIN_X} 28 Tm")
        lines.append(f"({_escape_pdf_text(footer)}) Tj")
        lines.append("ET")
        stream_data = "\n".join(lines).encode("latin-1", errors="replace")

        content_id = add_obj(
            f"<< /Length {len(stream_data)} >>\nstream\n".encode("ascii") + stream_data + b"\nendstream"
        )
        page_dict = (
            f"<< /Type /Page /Parent {pages_root_placeholder_id} 0 R "
            f"/MediaBox [0 0 {PAGE_WIDTH} {PAGE_HEIGHT}] "
            f"/Resources << /Font << /F1 {font_regular_id} 0 R /F2 {font_bold_id} 0 R >> >> "
            f"/Contents {content_id} 0 R >>"
        ).encode("ascii")
        page_ids.append(add_obj(page_dict))

    kids_str = " ".join(f"{pid} 0 R" for pid in page_ids)
    objects[pages_root_placeholder_id - 1] = (
        f"<< /Type /Pages /Kids [{kids_str}] /Count {len(page_ids)} >>"
    ).encode("ascii")

    catalog_id = add_obj(f"<< /Type /Catalog /Pages {pages_root_placeholder_id} 0 R >>".encode("ascii"))

    # Write PDF binary with xref table
    buf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets: List[int] = [0]
    for idx, obj in enumerate(objects, start=1):
        offsets.append(len(buf))
        buf.extend(f"{idx} 0 obj\n".encode("ascii"))
        buf.extend(obj)
        buf.extend(b"\nendobj\n")

    xref_pos = len(buf)
    buf.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    buf.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        buf.extend(f"{off:010d} 00000 n \n".encode("ascii"))

    buf.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root {catalog_id} 0 R >>\n"
        f"startxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return bytes(buf)
