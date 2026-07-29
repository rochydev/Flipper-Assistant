"""The Flipper Assistant — API FastAPI con streaming SSE.

Orden estricto de eventos en /api/chat:
  event: sources  (en cuanto acaba la recuperación, ANTES de llamar al LLM)
  event: token    (uno por delta)
  event: done     (métricas)
  event: error    (si algo revienta a mitad)

Emitir sources primero es deliberado: la recuperación tarda ~200 ms y la
generación varios segundos; ese hueco relleno con las fuentes hace la app
rápida y el RAG transparente.
"""
import json
import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

import config
from llm import ollama
from rag import prompt as prompt_mod
from rag.retriever import Retriever

state: dict = {"retriever": None, "index_error": None}


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        state["retriever"] = Retriever.load()
        print(f"[main] índice cargado: {len(state['retriever'].store)} chunks")
    except FileNotFoundError:
        state["index_error"] = (
            f"Índice no encontrado en {config.INDEX_PATH}. "
            "Ejecuta: python -m ingest.build_index"
        )
        print(f"[main] AVISO: {state['index_error']}")
    yield


app = FastAPI(title="The Flipper Assistant", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    messages: list[dict]


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def _snippet(chunk: dict, limit: int = 220) -> str:
    text = chunk["text"]
    if text.startswith("[") and "]\n" in text[:200]:
        text = text.split("]\n", 1)[1]
    return " ".join(text.split())[:limit]


async def _resolve_query(messages: list[dict]) -> str:
    """Última pregunta del usuario, reescrita a consulta autocontenida si es un
    seguimiento (hay historial previo)."""
    last = messages[-1]["content"]
    if len(messages) == 1:
        return last
    try:
        rewritten = await ollama.chat(
            prompt_mod.build_rewrite_messages(messages), temperature=0.0
        )
        rewritten = rewritten.strip().strip('"')
        return rewritten or last
    except ollama.OllamaError:
        return last


@app.post("/api/chat")
async def chat(req: ChatRequest):
    async def stream():
        if state["index_error"]:
            yield _sse("error", {"code": "no_index", "message": state["index_error"]})
            return
        if not req.messages or req.messages[-1].get("role") != "user":
            yield _sse("error", {"code": "bad_request", "message": "El último mensaje debe ser del usuario."})
            return

        t0 = time.time()
        try:
            query = await _resolve_query(req.messages)
            results = state["retriever"].search(query)
        except ollama.OllamaError as e:
            yield _sse("error", {"code": "ollama_down", "message": str(e)})
            return
        retrieval_ms = int((time.time() - t0) * 1000)

        sources = [
            {
                "n": n,
                "title": r["breadcrumb"][-1] if r["breadcrumb"] else r["path"],
                "breadcrumb": r["breadcrumb"],
                "url": r["url"],
                "source": r["source"],
                "snippet": _snippet(r),
                "score": r["score"],
                "dense_score": r["dense_score"],
            }
            for n, r in enumerate(results, 1)
        ]
        yield _sse("sources", {"sources": sources, "query": query})

        context = prompt_mod.format_context(results)
        llm_messages = prompt_mod.build_messages(req.messages, context)
        try:
            async for delta in ollama.chat_stream(llm_messages, temperature=0.2):
                yield _sse("token", {"delta": delta})
        except ollama.OllamaError as e:
            code = "model_missing" if "not found" in str(e).lower() else "ollama_down"
            yield _sse("error", {"code": code, "message": str(e)})
            return

        yield _sse(
            "done",
            {
                "model": config.CHAT_MODEL,
                "latency_ms": int((time.time() - t0) * 1000),
                "retrieval_ms": retrieval_ms,
            },
        )

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.get("/api/health")
async def health():
    ollama_state = await ollama.health()
    retriever = state["retriever"]
    index_info = {"indexed_chunks": 0, "index_date": None, "error": state["index_error"]}
    if retriever:
        index_info["indexed_chunks"] = len(retriever.store)
        index_info["index_date"] = datetime.fromtimestamp(
            Path(config.INDEX_PATH).stat().st_mtime, tz=timezone.utc
        ).isoformat()
    required = {config.EMBED_MODEL, config.CHAT_MODEL}
    available = set()
    for m in ollama_state["models"]:
        available.add(m)
        available.add(m.split(":")[0])
    missing = [m for m in required if m not in available and m.split(":")[0] not in available]
    return {
        **ollama_state,
        **index_info,
        "chat_model": config.CHAT_MODEL,
        "embed_model": config.EMBED_MODEL,
        "missing_models": missing,
    }


@app.get("/api/stats")
async def stats():
    retriever = state["retriever"]
    if not retriever:
        return {"total": 0, "by_source": {}}
    by_source: dict[str, int] = {}
    for c in retriever.store.chunks:
        by_source[c["source"]] = by_source.get(c["source"], 0) + 1
    return {"total": len(retriever.store), "by_source": by_source}
