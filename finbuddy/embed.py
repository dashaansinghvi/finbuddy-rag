"""Embeddings: BAAI/bge-small-en-v1.5 through fastembed.

Why this model: free, runs on CPU (ONNX, no PyTorch), ~67 MB, 384-dim vectors,
strong on retrieval benchmarks for its size. No API key, no cost, no data leaves
the server.
"""
import os
from functools import lru_cache
from pathlib import Path

import numpy as np

MODEL = "BAAI/bge-small-en-v1.5"
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "  # bge's retrieval prefix
CACHE = os.environ.get("FASTEMBED_CACHE_PATH", str(Path(__file__).resolve().parent.parent / ".fastembed_cache"))


@lru_cache(maxsize=1)
def _model():
    from fastembed import TextEmbedding
    return TextEmbedding(MODEL, cache_dir=CACHE)


def _norm(v: np.ndarray) -> np.ndarray:
    v = np.asarray(v, dtype="float32")
    return v / np.clip(np.linalg.norm(v, axis=1, keepdims=True), 1e-12, None)


def embed_passages(texts: list[str]) -> np.ndarray:
    return _norm(list(_model().embed(texts, batch_size=32)))


def embed_query(text: str) -> np.ndarray:
    return _norm(list(_model().embed([QUERY_PREFIX + text])))


RERANKER = "Xenova/ms-marco-MiniLM-L-6-v2"   # free cross-encoder, ~80 MB, CPU


@lru_cache(maxsize=1)
def _reranker():
    from fastembed.rerank.cross_encoder import TextCrossEncoder
    return TextCrossEncoder(RERANKER, cache_dir=CACHE)


def rerank(query: str, texts: list[str]) -> list[float]:
    """Cross-encoder relevance score for each (query, text) pair. Higher = more relevant."""
    if not texts:
        return []
    return [float(x) for x in _reranker().rerank(query, texts)]
