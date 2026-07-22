"""Recolecta los .md del corpus y les aplica la limpieza MkDocs previa al chunking.

Cada documento devuelto es un dict: {source, path, url, text}.
"""
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterator

import config

# Rutas de otros idiomas: comparten identificadores técnicos (CC1101, PA7...)
# y contaminarían BM25 si entraran al índice.
_LANG_RE = re.compile(r"[/\\](ru|zh|fr|de|ja|es|pt|it|ko|uk|tr)[/\\]", re.IGNORECASE)

_FENCE_RE = re.compile(r"^\s*(```|~~~)")
_IMAGE_ONLY_RE = re.compile(r"^\s*!\[[^\]]*\]\([^)]*\)\s*$")
_JINJA_RE = re.compile(r"\{\{.*?\}\}|\{%.*?%\}", re.DOTALL)
_HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
_ADMONITION_RE = re.compile(r'^(\s*)!!!\s+(\w+)(?:\s+"([^"]*)")?\s*$')

_ADMONITION_LABELS = {
    "note": "Nota",
    "tip": "Consejo",
    "warning": "Aviso",
    "danger": "Peligro",
    "info": "Info",
    "example": "Ejemplo",
    "bug": "Bug",
}


@dataclass
class SourceSpec:
    name: str
    root: Path                       # raíz desde la que se recolecta
    match: Callable[[Path], bool]    # filtro sobre la ruta relativa a root
    url_for: Callable[[Path], str]   # ruta relativa -> URL pública


def _docs_url(rel: Path) -> str:
    # docs.flipper.net sirve las páginas sin extensión y sin el prefijo content/
    parts = list(rel.with_suffix("").parts)
    if parts and parts[0] == "content":
        parts = parts[1:]
    if parts and parts[-1] == "index":
        parts = parts[:-1]
    return "https://docs.flipper.net/" + "/".join(parts)


def _firmware_url(rel: Path) -> str:
    return (
        "https://github.com/flipperdevices/flipperzero-firmware/blob/dev/documentation/"
        + rel.as_posix()
    )


def _awesome_url(rel: Path) -> str:
    return "https://github.com/djsime1/awesome-flipperzero/blob/main/" + rel.as_posix()


def get_sources() -> list[SourceSpec]:
    corpus = config.CORPUS_DIR
    return [
        SourceSpec(
            name="flipper-docs",
            root=corpus / "docs" / "en",
            match=lambda p: p.suffix == ".md",
            url_for=_docs_url,
        ),
        SourceSpec(
            name="flipperzero-firmware",
            root=corpus / "flipperzero-firmware" / "documentation",
            match=lambda p: p.suffix == ".md",
            url_for=_firmware_url,
        ),
        SourceSpec(
            name="awesome-flipperzero",
            root=corpus / "awesome-flipperzero",
            match=lambda p: p.name == "README.md",
            url_for=_awesome_url,
        ),
    ]


def strip_frontmatter(text: str) -> str:
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            return text[end + 4 :]
    return text


def clean_markdown(text: str) -> str:
    """Limpieza MkDocs Material. Conserva intactos los bloques de código y tablas."""
    text = strip_frontmatter(text)

    out_lines: list[str] = []
    in_fence = False
    dedent_admonition = False

    for line in text.splitlines():
        if _FENCE_RE.match(line):
            in_fence = not in_fence
            dedent_admonition = False
            out_lines.append(line)
            continue

        if in_fence:
            # Dentro de un fence no se toca nada.
            out_lines.append(line)
            continue

        adm = _ADMONITION_RE.match(line)
        if adm:
            label = _ADMONITION_LABELS.get(adm.group(2).lower(), adm.group(2).capitalize())
            title = adm.group(3) or ""
            out_lines.append(f"{adm.group(1)}{label}: {title}".rstrip())
            dedent_admonition = True
            continue

        if dedent_admonition:
            if line.startswith("    "):
                line = line[4:]
            elif line.strip():
                dedent_admonition = False

        line = _JINJA_RE.sub("", line)
        if _IMAGE_ONLY_RE.match(line):
            continue
        # Tags HTML fuera de fences: fuera el tag, se conserva el texto interior.
        # (El README de awesome-flipperzero abre con un bloque de badges en HTML puro.)
        line = re.sub(r"</?[a-zA-Z][^>]*>", " ", line).rstrip()
        out_lines.append(line)

    cleaned = "\n".join(out_lines)
    # Comentarios HTML y macros Jinja multilínea (fuera de fences ya filtrados línea
    # a línea; los multilínea raros se barren aquí sobre el texto completo).
    cleaned = _HTML_COMMENT_RE.sub("", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def load_documents() -> Iterator[dict]:
    for spec in get_sources():
        if not spec.root.exists():
            print(f"[loader] AVISO: no existe {spec.root} — ¿has clonado el corpus?", file=sys.stderr)
            continue
        for path in sorted(spec.root.rglob("*.md")):
            rel = path.relative_to(spec.root)
            if _LANG_RE.search("/" + rel.as_posix()):
                continue
            if not spec.match(rel):
                continue
            raw = path.read_text(encoding="utf-8", errors="replace")
            text = clean_markdown(raw)
            if not text:
                continue
            yield {
                "source": spec.name,
                "path": rel.as_posix(),
                "url": spec.url_for(rel),
                "text": text,
            }


if __name__ == "__main__":
    docs = list(load_documents())
    by_source: dict[str, int] = {}
    for d in docs:
        by_source[d["source"]] = by_source.get(d["source"], 0) + 1
    print(f"{len(docs)} documentos")
    for s, n in by_source.items():
        print(f"  {s}: {n}")
