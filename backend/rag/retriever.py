"""Recuperación híbrida: denso (bge-m3) + BM25, fusionados con RRF.

Los embeddings densos entienden "cómo leo una tarjeta" en cualquier idioma,
pero son malos con literales tipo CC1101, PA7 o .sub; BM25 los clava. RRF
combina ambos rankings sin tener que calibrar pesos.

CLI de validación: python -m rag.retriever "125 kHz card"
"""
import re
import sys

from rank_bm25 import BM25Okapi

import config
from llm import ollama
from rag.store import VectorStore

# Preserva alfanuméricos mixtos: cc1101, pa7, 125khz, .sub deben sobrevivir
# como un solo token. Minúsculas, split por todo lo que no sea [a-z0-9.],
# sin stemming.
_TOKEN_RE = re.compile(r"[^a-z0-9.]+")


def tokenize(text: str) -> list[str]:
    tokens = _TOKEN_RE.split(text.lower())
    # fuera puntos colgantes ("file." -> "file") pero .sub/.ir se conservan
    return [t.rstrip(".") if len(t.rstrip(".")) else t for t in tokens if t and t != "."]


class Retriever:
    def __init__(self, store: VectorStore):
        self.store = store
        self.bm25 = BM25Okapi([tokenize(c["text"]) for c in store.chunks])

    @classmethod
    def load(cls) -> "Retriever":
        return cls(VectorStore.load())

    def _dense_ranks(self, query_vec: list[float]) -> list[tuple[int, float]]:
        return self.store.search(query_vec, config.TOP_K_DENSE)

    def _bm25_ranks(self, query: str) -> list[tuple[int, float]]:
        scores = self.bm25.get_scores(tokenize(query))
        order = sorted(range(len(scores)), key=lambda i: -scores[i])[: config.TOP_K_BM25]
        return [(i, float(scores[i])) for i in order if scores[i] > 0]

    def search(self, query: str, query_vec: list[float] | None = None) -> list[dict]:
        """Top-k final por Reciprocal Rank Fusion sobre ambas listas."""
        if query_vec is None:
            query_vec = ollama.embed([query])[0]

        dense = self._dense_ranks(query_vec)
        sparse = self._bm25_ranks(query)

        rrf: dict[int, float] = {}
        for ranking in (dense, sparse):
            for rank, (idx, _score) in enumerate(ranking):
                rrf[idx] = rrf.get(idx, 0.0) + 1.0 / (config.RRF_K + rank + 1)

        dense_scores = dict(dense)
        top = sorted(rrf.items(), key=lambda kv: -kv[1])[: config.TOP_K_FINAL]
        results = []
        for idx, fused in top:
            chunk = self.store.chunks[idx]
            results.append(
                {
                    **chunk,
                    "score": round(fused, 4),
                    "dense_score": round(dense_scores.get(idx, 0.0), 4),
                    "in_bm25": idx in {i for i, _ in sparse},
                }
            )
        return results


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit('Uso: python -m rag.retriever "consulta"')
    query = " ".join(sys.argv[1:])
    retriever = Retriever.load()
    results = retriever.search(query)
    print(f"consulta: {query!r}\n")
    for n, r in enumerate(results, 1):
        crumb = " > ".join(r["breadcrumb"])
        origin = f"dense={r['dense_score']}" + (" +bm25" if r["in_bm25"] else "")
        print(f"[{n}] rrf={r['score']}  ({origin})  {r['source']}/{r['path']}")
        print(f"    {crumb}")
        snippet = " ".join(r["text"].split())[:180]
        print(f"    {snippet}\n")


if __name__ == "__main__":
    main()
