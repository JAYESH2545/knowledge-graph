from __future__ import annotations

import hashlib
import unicodedata


def hash_chunk_content(text: str) -> str:
    """Hash chunk text after Unicode and whitespace normalization."""
    normalized = unicodedata.normalize("NFKC", text)
    normalized = " ".join(normalized.split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()
