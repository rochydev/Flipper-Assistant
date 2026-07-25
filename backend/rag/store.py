"""Índice vectorial en NumPy, persistido en .npz.

Decisión de ingeniería consciente, no un atajo: el corpus son unos cientos de
chunks (~534 × 1024 floats ≈ 2 MB). Una vector DB como Qdrant o Chroma añade un
servicio, un cliente y un esquema para algo que aquí es un producto matricial
de microsegundos sobre una matriz que cabe de sobra en RAM. La interfaz
(add / search / save / load) está aislada precisamente para que, si el corpus
creciera dos órdenes de magnitud, se pueda sustituir por Qdrant sin tocar el
resto del pipeline.
"""
import json
from pathlib import Path

import numpy as np

import config


class VectorStore:
    def __init__(self, dim: int = config.EMBED_DIM):
        self.dim = dim
        self.vectors = np.empty((0, dim), dtype=np.float32)
        self.chunks: list[dict] = []

    def __len__(self) -> int:
        return len(self.chunks)

    def add(self, vectors: list[list[float]], chunks: list[dict]) -> None:
        assert len(vectors) == len(chunks)
        mat = np.asarray(vectors, dtype=np.float32)
        # normalizamos al añadir: el coseno queda en un simple producto escalar
        mat /= np.linalg.norm(mat, axis=1, keepdims=True) + 1e-12
        self.vectors = np.vstack([self.vectors, mat])
        self.chunks.extend(chunks)

    def search(self, query_vec: list[float], k: int) -> list[tuple[int, float]]:
        """Top-k por similitud coseno. Devuelve [(índice_de_chunk, score)]."""
        if not self.chunks:
            return []
        q = np.asarray(query_vec, dtype=np.float32)
        q /= np.linalg.norm(q) + 1e-12
        scores = self.vectors @ q
        k = min(k, len(scores))
        top = np.argpartition(-scores, k - 1)[:k]
        top = top[np.argsort(-scores[top])]
        return [(int(i), float(scores[i])) for i in top]

    def save(self, path: Path = config.INDEX_PATH) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(
            path,
            vectors=self.vectors,
            chunks=np.frombuffer(
                json.dumps(self.chunks, ensure_ascii=False).encode("utf-8"), dtype=np.uint8
            ),
        )

    @classmethod
    def load(cls, path: Path = config.INDEX_PATH) -> "VectorStore":
        data = np.load(path)
        store = cls(dim=data["vectors"].shape[1] if data["vectors"].size else config.EMBED_DIM)
        store.vectors = data["vectors"].astype(np.float32)
        store.chunks = json.loads(bytes(data["chunks"]).decode("utf-8"))
        return store
