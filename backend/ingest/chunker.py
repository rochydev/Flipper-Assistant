"""Chunking consciente de la jerarquía de headers.

Cada chunk lleva prependida su ruta jerárquica ("[Sub-GHz > Read RAW]") para que
el embedding sepa de qué habla aunque el texto sea "pulsa OK para guardar".

Reglas duras:
- Un `#` dentro de un bloque de código NO es un header (flag de fence).
- Nunca se parte un bloque de código por la mitad.
- Secciones > MAX_CHUNK_CHARS se parten por párrafos con solapamiento.
- Chunks con menos de MIN_CHUNK_CHARS útiles se descartan.

CLI: `python -m ingest.chunker` vuelca todos los chunks a data/chunks.json
para inspección a ojo antes de embeber nada.
"""
import json
import re
from typing import Iterator

import config
from ingest import loader

_HEADER_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
_FENCE_RE = re.compile(r"^\s*(```|~~~)")


def _breadcrumb_prefix(breadcrumb: list[str]) -> str:
    return f"[{' > '.join(breadcrumb)}]\n" if breadcrumb else ""


def _split_paragraphs(text: str) -> list[str]:
    """Párrafos separados por línea en blanco, tratando cada bloque de código
    fenced como un párrafo atómico que jamás se parte."""
    paragraphs: list[str] = []
    current: list[str] = []
    in_fence = False
    for line in text.splitlines():
        if _FENCE_RE.match(line):
            if not in_fence and current:
                # arranca fence: cierra el párrafo de texto anterior
                paragraphs.append("\n".join(current))
                current = []
            in_fence = not in_fence
            current.append(line)
            if not in_fence:
                paragraphs.append("\n".join(current))
                current = []
            continue
        if in_fence:
            current.append(line)
            continue
        if not line.strip():
            if current:
                paragraphs.append("\n".join(current))
                current = []
            continue
        current.append(line)
    if current:
        paragraphs.append("\n".join(current))
    return paragraphs


def _split_oversized(text: str, breadcrumb: list[str]) -> Iterator[str]:
    """Parte una sección grande por párrafos con solapamiento, repitiendo el
    breadcrumb en cada trozo. Un bloque de código nunca se corta: si no cabe,
    el chunk se pasa de tamaño y punto."""
    prefix = _breadcrumb_prefix(breadcrumb)
    budget = config.MAX_CHUNK_CHARS - len(prefix)
    paragraphs = _split_paragraphs(text)

    pieces: list[str] = []
    size = 0
    for para in paragraphs:
        if size and size + len(para) + 2 > budget:
            yield prefix + "\n\n".join(pieces)
            # solapamiento: arrastra la cola del trozo anterior, salvo que el
            # corte caiga dentro de un bloque de código (fences desbalanceados)
            tail = "\n\n".join(pieces)[-config.CHUNK_OVERLAP :]
            if tail.count("```") % 2 or tail.count("~~~") % 2:
                tail = ""
            pieces = [tail, para] if tail else [para]
            size = len(tail) + len(para) + 2
        else:
            pieces.append(para)
            size += len(para) + 2
    if pieces:
        yield prefix + "\n\n".join(pieces)


def chunk_document(doc: dict) -> Iterator[dict]:
    """Trocea un documento por secciones de header, manteniendo la pila de
    headers como breadcrumb."""
    stack: list[tuple[int, str]] = []  # (nivel, título)
    section_lines: list[str] = []
    in_fence = False
    counter = 0

    def flush() -> Iterator[dict]:
        nonlocal counter, section_lines
        body = "\n".join(section_lines).strip()
        section_lines = []
        if not body:
            return
        # Texto antes del primer header: el nombre del fichero como breadcrumb
        # de respaldo, para que el chunk no quede sin contexto.
        breadcrumb = [t for _, t in stack] or [
            doc["path"].rsplit("/", 1)[-1].removesuffix(".md").replace("-", " ").replace("_", " ")
        ]
        prefix = _breadcrumb_prefix(breadcrumb)
        full = prefix + body
        parts = (
            _split_oversized(body, breadcrumb)
            if len(full) > config.MAX_CHUNK_CHARS
            else [full]
        )
        for part in parts:
            useful = len(part) - len(prefix)
            if useful < config.MIN_CHUNK_CHARS:
                continue
            counter += 1
            yield {
                "id": f"{doc['source']}::{doc['path']}::{counter}",
                "source": doc["source"],
                "path": doc["path"],
                "breadcrumb": breadcrumb,
                "url": doc["url"],
                "text": part,
            }

    for line in doc["text"].splitlines():
        if _FENCE_RE.match(line):
            in_fence = not in_fence
            section_lines.append(line)
            continue
        header = None if in_fence else _HEADER_RE.match(line)
        if header:
            yield from flush()
            level = len(header.group(1))
            # fuera anclas MkDocs ({#anchor}) y markup residual del título
            title = re.sub(r"\s*\{#[^}]*\}", "", header.group(2)).strip()
            while stack and stack[-1][0] >= level:
                stack.pop()
            stack.append((level, title))
        else:
            section_lines.append(line)
    yield from flush()


def chunk_all() -> list[dict]:
    chunks: list[dict] = []
    for doc in loader.load_documents():
        chunks.extend(chunk_document(doc))
    return chunks


if __name__ == "__main__":
    chunks = chunk_all()
    config.CHUNKS_PATH.parent.mkdir(parents=True, exist_ok=True)
    config.CHUNKS_PATH.write_text(
        json.dumps(chunks, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    by_source: dict[str, int] = {}
    sizes = []
    for c in chunks:
        by_source[c["source"]] = by_source.get(c["source"], 0) + 1
        sizes.append(len(c["text"]))
    print(f"{len(chunks)} chunks -> {config.CHUNKS_PATH}")
    for s, n in sorted(by_source.items()):
        print(f"  {s}: {n}")
    if sizes:
        sizes.sort()
        print(
            f"  tamaño: min={sizes[0]} p50={sizes[len(sizes)//2]} "
            f"p95={sizes[int(len(sizes)*0.95)]} max={sizes[-1]}"
        )
