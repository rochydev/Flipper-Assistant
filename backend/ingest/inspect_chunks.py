"""Inspección rápida de chunks.json: muestras por fuente y sanity checks."""
import json

import config

chunks = json.loads(config.CHUNKS_PATH.read_text(encoding="utf-8"))

seen = set()
for c in chunks:
    if c["source"] not in seen:
        seen.add(c["source"])
        print("=" * 80)
        print(c["id"])
        print(c["url"])
        print("-" * 40)
        print(c["text"][:600])
        print()

big = max(chunks, key=lambda c: len(c["text"]))
print("=" * 80)
print("MAS GRANDE", len(big["text"]), big["id"])
print(big["text"][:400])

fence = "`" * 3
bad_jinja = [c["id"] for c in chunks if "{{" in c["text"] or "{%" in c["text"]]
bad_fence = [
    c["id"]
    for c in chunks
    if c["text"].count(fence) % 2 or c["text"].count("~~~") % 2
]
no_breadcrumb = [c["id"] for c in chunks if not c["text"].startswith("[")]
print()
print("jinja restante:", len(bad_jinja), bad_jinja[:3])
print("fences desbalanceados:", len(bad_fence), bad_fence[:5])
print("sin breadcrumb:", len(no_breadcrumb), no_breadcrumb[:5])
