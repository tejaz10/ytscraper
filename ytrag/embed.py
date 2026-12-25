"""Pluggable embedder.

One backend today (sentence-transformers), but everything downstream talks to
the Protocol, so swapping the model is a config change plus `ytrag reindex`.
"""

import contextlib
import io
import math
import re
import sys
from collections.abc import Iterable
from typing import Protocol

from ytrag.config import EMBED_BACKEND, EMBED_BATCH, EMBED_MODEL, EMBED_QUERY_PREFIX

# Noise the model loader prints from a compiled extension, which no env var
# turns off. Filtered rather than suppressed wholesale: anything that is not
# one of these still reaches stderr, so real failures are never hidden.
_BENIGN = re.compile(
    r"unauthenticated requests to the HF Hub|Loading weights:|^\s*$"
)


@contextlib.contextmanager
def _quiet_load():
    """Swallow the known-benign loader chatter, re-emit everything else."""
    captured = io.StringIO()
    try:
        with contextlib.redirect_stderr(captured):
            yield
    finally:
        for line in captured.getvalue().splitlines():
            if not _BENIGN.search(line):
                print(line, file=sys.stderr)


class Embedder(Protocol):
    name: str
    dim: int

    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


class SentenceTransformerEmbedder:
    """Local embeddings. Default is bge-m3 (1024-dim, multilingual).

    bge-m3 needs no instruction prefix. Some other models do, and only on the
    query side — bge-*-en-v1.5 wants "Represent this sentence for searching
    relevant passages: ". That is what EMBED_QUERY_PREFIX is for. Getting this
    wrong degrades results silently: no error, just worse answers.
    """

    def __init__(self, model_name: str = EMBED_MODEL, batch_size: int = EMBED_BATCH):
        from sentence_transformers import SentenceTransformer

        self.name = model_name
        self.batch_size = batch_size
        with _quiet_load():
            self.model = SentenceTransformer(model_name)
        # Renamed in sentence-transformers 6; keep working on older pins too.
        get_dim = getattr(self.model, "get_embedding_dimension", None) or (
            self.model.get_sentence_embedding_dimension
        )
        self.dim = int(get_dim())

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        vectors = self.model.encode(
            texts,
            batch_size=self.batch_size,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return [v.tolist() for v in vectors]

    def embed_query(self, text: str) -> list[float]:
        vector = self.model.encode(
            EMBED_QUERY_PREFIX + text,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return vector.tolist()


class FastEmbedEmbedder:
    """ONNX-backed embeddings for hosts where PyTorch exceeds the memory budget."""

    def __init__(self, model_name: str = EMBED_MODEL, batch_size: int = EMBED_BATCH):
        from fastembed import TextEmbedding

        model_aliases = {
            "all-MiniLM-L6-v2": "sentence-transformers/all-MiniLM-L6-v2",
        }
        self.name = model_name
        self.batch_size = batch_size
        self.model = TextEmbedding(
            model_name=model_aliases.get(model_name, model_name),
            threads=1,
        )
        self.dim = self.model.embedding_size

    @staticmethod
    def _normalize(vector: Iterable[float]) -> list[float]:
        values = [float(value) for value in vector]
        norm = math.sqrt(sum(value * value for value in values))
        if norm == 0:
            raise ValueError("Embedding model returned a zero-length vector.")
        return [value / norm for value in values]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        vectors = self.model.embed(texts, batch_size=self.batch_size)
        return [self._normalize(vector) for vector in vectors]

    def embed_query(self, text: str) -> list[float]:
        vector = next(
            iter(self.model.embed([EMBED_QUERY_PREFIX + text], batch_size=1))
        )
        return self._normalize(vector)


_EMBEDDER: Embedder | None = None


def get_embedder() -> Embedder:
    """Load the configured embedder once per process."""
    global _EMBEDDER
    if _EMBEDDER is None:
        if EMBED_BACKEND == "sentence-transformers":
            _EMBEDDER = SentenceTransformerEmbedder()
        elif EMBED_BACKEND == "fastembed":
            _EMBEDDER = FastEmbedEmbedder()
        else:
            raise ValueError(
                f"Unknown YTRAG_EMBED_BACKEND {EMBED_BACKEND!r}; "
                "choose 'sentence-transformers' or 'fastembed'."
            )
    return _EMBEDDER
