"""Cliente mínimo de Ollama: embed() y chat_stream().

Sin SDK: la API de Ollama son dos endpoints JSON y aquí no hace falta más.
- embed / embed_async  -> POST /api/embed   (batching incluido)
- chat_stream          -> POST /api/chat    (NDJSON en streaming)
"""
import json
from typing import AsyncIterator

import httpx

import config

EMBED_BATCH = 32


class OllamaError(RuntimeError):
    pass


def _embed_payload(texts: list[str], model: str) -> dict:
    return {"model": model, "input": texts}


def embed(texts: list[str], model: str = config.EMBED_MODEL) -> list[list[float]]:
    """Embeddings síncronos (ingesta y CLI). Batching para no reventar Ollama."""
    out: list[list[float]] = []
    with httpx.Client(base_url=config.OLLAMA_URL, timeout=300.0) as client:
        for i in range(0, len(texts), EMBED_BATCH):
            batch = texts[i : i + EMBED_BATCH]
            resp = client.post("/api/embed", json=_embed_payload(batch, model))
            _raise_for_status(resp)
            out.extend(resp.json()["embeddings"])
    return out


async def embed_async(
    texts: list[str], model: str = config.EMBED_MODEL
) -> list[list[float]]:
    async with httpx.AsyncClient(base_url=config.OLLAMA_URL, timeout=120.0) as client:
        resp = await client.post("/api/embed", json=_embed_payload(texts, model))
        _raise_for_status(resp)
        return resp.json()["embeddings"]


async def chat(
    messages: list[dict], model: str = config.CHAT_MODEL, **options
) -> str:
    """Chat sin streaming (para reescritura de consultas de seguimiento)."""
    async with httpx.AsyncClient(base_url=config.OLLAMA_URL, timeout=300.0) as client:
        resp = await client.post(
            "/api/chat",
            json={"model": model, "messages": messages, "stream": False, "options": options},
        )
        _raise_for_status(resp)
        return resp.json()["message"]["content"]


async def chat_stream(
    messages: list[dict], model: str = config.CHAT_MODEL, **options
) -> AsyncIterator[str]:
    """Deltas de texto según los va generando el modelo."""
    async with httpx.AsyncClient(base_url=config.OLLAMA_URL, timeout=None) as client:
        async with client.stream(
            "POST",
            "/api/chat",
            json={"model": model, "messages": messages, "stream": True, "options": options},
        ) as resp:
            _raise_for_status(resp)
            async for line in resp.aiter_lines():
                if not line.strip():
                    continue
                data = json.loads(line)
                if err := data.get("error"):
                    raise OllamaError(err)
                if delta := data.get("message", {}).get("content"):
                    yield delta
                if data.get("done"):
                    return


async def health() -> dict:
    """Estado de Ollama y modelos disponibles, para /api/health."""
    try:
        async with httpx.AsyncClient(base_url=config.OLLAMA_URL, timeout=5.0) as client:
            resp = await client.get("/api/tags")
            resp.raise_for_status()
            models = [m["name"] for m in resp.json().get("models", [])]
            return {"ollama": "ok", "models": models}
    except (httpx.HTTPError, OSError) as e:
        return {"ollama": "down", "error": str(e), "models": []}


def _raise_for_status(resp: httpx.Response) -> None:
    if resp.status_code >= 400:
        try:
            detail = resp.json().get("error", resp.text)
        except (json.JSONDecodeError, KeyError):
            detail = getattr(resp, "text", str(resp.status_code))
        raise OllamaError(f"Ollama HTTP {resp.status_code}: {detail}")


if __name__ == "__main__":
    # test de humo: python -m llm.ollama
    vecs = embed(["how to read a 125 kHz card", "cómo leer una tarjeta de 125 kHz"])
    import math

    dim = len(vecs[0])
    dot = sum(a * b for a, b in zip(vecs[0], vecs[1]))
    na = math.sqrt(sum(a * a for a in vecs[0]))
    nb = math.sqrt(sum(b * b for b in vecs[1]))
    print(f"dim={dim}  cos(EN,ES)={dot / (na * nb):.4f}")
