"""CLI: corpus -> chunks -> embeddings -> índice .npz en disco.

Uso: python -m ingest.build_index
"""
import json
import time

import config
from ingest import chunker
from llm import ollama
from rag.store import VectorStore


def main() -> None:
    t0 = time.time()
    chunks = chunker.chunk_all()
    if not chunks:
        raise SystemExit(
            f"0 chunks. ¿Está clonado el corpus en {config.CORPUS_DIR}?"
        )

    # chunks.json se persiste también: BM25 y el frontend (stats) lo reutilizan
    config.CHUNKS_PATH.parent.mkdir(parents=True, exist_ok=True)
    config.CHUNKS_PATH.write_text(
        json.dumps(chunks, ensure_ascii=False), encoding="utf-8"
    )

    by_source: dict[str, int] = {}
    for c in chunks:
        by_source[c["source"]] = by_source.get(c["source"], 0) + 1
    print(f"{len(chunks)} chunks:")
    for s, n in sorted(by_source.items()):
        print(f"  {s}: {n}")

    print(f"Embebiendo con {config.EMBED_MODEL}...")
    store = VectorStore()
    texts = [c["text"] for c in chunks]
    done = 0
    step = 128
    for i in range(0, len(texts), step):
        vecs = ollama.embed(texts[i : i + step])
        store.add(vecs, chunks[i : i + step])
        done += len(vecs)
        print(f"  {done}/{len(texts)}", flush=True)

    store.save()
    print(f"Índice: {config.INDEX_PATH} ({len(store)} vectores, dim {store.dim})")
    print(f"Total: {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
