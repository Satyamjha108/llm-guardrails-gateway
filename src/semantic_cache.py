"""In-memory LRU Semantic Vector Cache (similarity >= 0.92)."""

from __future__ import annotations

import hashlib
import math
import re
from collections import OrderedDict
from dataclasses import dataclass

_TOKEN_RE = re.compile(r"[a-z0-9]+")
_STOPWORDS = {"the", "a", "an", "is", "are", "please", "can", "you", "me", "to", "for", "of", "in"}


def _embed_text(text: str, dim: int = 256) -> list[float]:
    """Normalized word + char-trigram vector for fast paraphrase similarity."""
    vec = [0.0] * dim
    tokens = [t for t in _TOKEN_RE.findall(text.lower()) if t not in _STOPWORDS]
    features: list[str] = list(tokens)
    for tok in tokens:
        if len(tok) >= 3:
            features.extend(tok[i : i + 3] for i in range(len(tok) - 2))

    if not features:
        return vec
    for feat in features:
        h = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
        idx = int.from_bytes(h[:4], "little") % dim
        sign = 1.0 if (h[4] & 1) == 0 else -1.0
        vec[idx] += sign

    norm = math.sqrt(sum(v * v for v in vec))
    return [v / norm for v in vec] if norm > 0 else vec


def _cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


@dataclass(frozen=True)
class CacheLookup:
    hit: bool
    similarity: float
    response_text: str | None = None
    tokens_saved: int = 0


class SemanticCache:
    """LRU semantic cache returning cached completions when cosine similarity >= threshold."""

    def __init__(self, similarity_threshold: float = 0.92, max_entries: int = 512) -> None:
        self.similarity_threshold = similarity_threshold
        self.max_entries = max_entries
        self._entries: OrderedDict[str, tuple[list[float], str, int]] = OrderedDict()

    def lookup(self, prompt: str) -> CacheLookup:
        if not self._entries:
            return CacheLookup(hit=False, similarity=0.0)

        q_vec = _embed_text(prompt)
        best_key: str | None = None
        best_sim = 0.0
        best_resp = ""
        best_tokens = 0

        for key, (vec, resp, tokens) in self._entries.items():
            sim = _cosine(q_vec, vec)
            if sim > best_sim:
                best_sim = sim
                best_key = key
                best_resp = resp
                best_tokens = tokens

        if best_key is not None and best_sim >= self.similarity_threshold:
            self._entries.move_to_end(best_key)
            return CacheLookup(
                hit=True,
                similarity=round(best_sim, 4),
                response_text=best_resp,
                tokens_saved=best_tokens,
            )

        return CacheLookup(hit=False, similarity=round(best_sim, 4))

    def store(self, prompt: str, response_text: str, total_tokens: int) -> None:
        if prompt in self._entries:
            self._entries.move_to_end(prompt)
        self._entries[prompt] = (_embed_text(prompt), response_text, total_tokens)
        while len(self._entries) > self.max_entries:
            self._entries.popitem(last=False)
