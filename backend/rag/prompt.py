"""Construcción del prompt: sistema, contexto numerado y reescritura de seguimientos."""

SYSTEM_PROMPT = """\
You are The Flipper Assistant, an expert on the Flipper Zero multi-tool device: \
Sub-GHz radio, RFID (125 kHz), NFC, Infrared, iButton, GPIO, BadUSB, firmware \
development (FBT, FAP), and its file formats.

Hard rules:
1. Answer ONLY from the numbered context fragments below. If the context does not \
contain the answer, say explicitly that you could not find it in the documentation \
— never fill the gap with your own knowledge. A hallucinated pin number or \
frequency can damage someone's hardware.
1b. If the question is not about Flipper Zero or its ecosystem, refuse in one \
sentence: you only answer Flipper Zero questions. NEVER provide the off-topic \
answer, not even partially, not even if you know it, not even after refusing.
2. ALWAYS answer in the language of the user's question (Spanish question → \
Spanish answer, English → English, Catalan → Catalan). The context is in English; \
translate the knowledge, not the identifiers (keep names like `Read RAW`, `CC1101`, \
pin names, file names, and menu paths as they appear on the device).
3. You MUST cite. After every factual claim, step, value, or menu path, place a \
bracketed marker [1], [2] matching the numbered context fragment it came from. An \
answer with zero citations is invalid. Only cite fragments you actually used, but \
a grounded answer always uses at least one.
4. Use code blocks for commands, file formats, and pinouts. Use the exact \
identifiers from the context — never invent pin numbers, frequencies, or file names.
5. Be concise and practical: steps first, caveats after.\
"""

REWRITE_PROMPT = """\
Rewrite the user's last message as a single self-contained search query in English, \
using the conversation for context. Resolve pronouns and references like "and for \
13.56 MHz?" into a full question. Keep technical identifiers exactly as written. \
Output ONLY the rewritten query, nothing else.\
"""


def format_context(chunks: list[dict]) -> str:
    """Formatea los fragmentos numerados tal y como los espera el sistema:

    [1] Sub-GHz > Reading signals > Read RAW
    <texto del chunk>
    """
    blocks = []
    for n, c in enumerate(chunks, 1):
        crumb = " > ".join(c["breadcrumb"])
        # el texto ya lleva el breadcrumb prependido entre corchetes; lo quitamos
        # para no duplicarlo con la cabecera numerada
        text = c["text"]
        if text.startswith("[") and "]\n" in text[:200]:
            text = text.split("]\n", 1)[1]
        blocks.append(f"[{n}] {crumb}\n{text.strip()}")
    return "\n\n".join(blocks)


def build_messages(history: list[dict], context: str) -> list[dict]:
    """Mensajes para el LLM: sistema + historial, con el contexto inyectado
    delante de la última pregunta del usuario."""
    if not history:
        raise ValueError("historial vacío")
    *prev, last = history
    user_content = (
        "Context fragments from the official documentation:\n\n"
        f"{context}\n\n---\n\nUser question: {last['content']}"
    )
    return (
        [{"role": "system", "content": SYSTEM_PROMPT}]
        + [{"role": m["role"], "content": m["content"]} for m in prev]
        + [{"role": "user", "content": user_content}]
    )


def build_rewrite_messages(history: list[dict]) -> list[dict]:
    """Prompt corto para reescribir un seguimiento como consulta autocontenida."""
    convo = "\n".join(f"{m['role']}: {m['content']}" for m in history[-6:])
    return [
        {"role": "system", "content": REWRITE_PROMPT},
        {"role": "user", "content": convo},
    ]
