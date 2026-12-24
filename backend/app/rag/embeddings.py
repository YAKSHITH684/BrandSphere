import hashlib
import math
import re
from functools import lru_cache
from typing import List, Tuple

import numpy as np

from app.core.config import get_settings

HASH_DIM = 384
_TOKEN_RE = re.compile(r"[a-z0-9]{2,}")


def _local_hash_embed(texts: List[str]) -> List[List[float]]:
    """Deterministic L2-normalized feature-hashing embeddings (offline, zero model download)."""
    vectors: List[List[float]] = []
    for text in texts:
        vec = np.zeros(HASH_DIM, dtype=np.float32)
        lowered = text.lower()
        tokens = _TOKEN_RE.findall(lowered)
        for tok in tokens:
            h = int(hashlib.blake2b(tok.encode("utf-8"), digest_size=8).hexdigest(), 16)
            vec[h % HASH_DIM] += 1.0 if ((h >> 8) & 1) == 0 else -1.0
        # Character 3-grams for partial word / phrase matching
        compact = re.sub(r"\s+", " ", lowered)
        for i in range(max(0, len(compact) - 2)):
            gram = compact[i : i + 3]
            h = int(hashlib.blake2b(gram.encode("utf-8"), digest_size=8).hexdigest(), 16)
            vec[h % HASH_DIM] += 0.25
        norm = float(np.linalg.norm(vec))
        if norm > 0:
            vec /= norm
        vectors.append([round(float(x), 6) for x in vec])
    return vectors


@lru_cache
def _load_sentence_transformer(model_name: str):
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(model_name)


def embed_texts(texts: List[str]) -> Tuple[List[List[float]], str, str]:
    """Return (vectors, provider_used, model_name)."""
    if not texts:
        return [], "local-hash", "hashed-bow-384"

    settings = get_settings()
    provider = settings.EMBEDDING_PROVIDER.lower().strip()

    if provider in ("sentence-transformers", "auto"):
        try:
            model = _load_sentence_transformer(settings.EMBEDDING_MODEL)
            arr = model.encode(texts, normalize_embeddings=True)
            return arr.tolist(), "sentence-transformers", settings.EMBEDDING_MODEL
        except Exception:
            if provider == "sentence-transformers":
                # Fall back explicitly so local dev stays usable, recording actual provider used
                return _local_hash_embed(texts), "local-hash", "hashed-bow-384"

    return _local_hash_embed(texts), "local-hash", "hashed-bow-384"


def cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    a = np.asarray(vec_a, dtype=np.float32)
    b = np.asarray(vec_b, dtype=np.float32)
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0.0 or math.isnan(denom):
        return 0.0
    return float(np.dot(a, b) / denom)
