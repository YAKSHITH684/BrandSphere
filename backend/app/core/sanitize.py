import re
from typing import Optional
from urllib.parse import urlparse

_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def clean_text(value: Optional[str], max_length: int = 10000) -> str:
    """Strip unsafe control characters and cap length without mutating valid prose."""
    if value is None:
        return ""
    cleaned = _CONTROL_CHARS.sub("", str(value)).strip()
    if len(cleaned) > max_length:
        cleaned = cleaned[:max_length]
    return cleaned


def clean_optional_url(value: Optional[str]) -> Optional[str]:
    """Allow only http/https URLs; return None for blank strings."""
    if value is None:
        return None
    raw = value.strip()
    if not raw:
        return None
    if not raw.startswith(("http://", "https://")):
        raw = f"https://{raw}"
    parsed = urlparse(raw)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("URL must be a valid http:// or https:// address.")
    return raw[:500]
