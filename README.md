<div align="center">

<img src="docs/logo.png" alt="The Flipper Assistant" width="120" />

# The Flipper Assistant

**Asistente conversacional con RAG sobre la documentación del Flipper Zero.**
Pregunta en español, catalán o inglés y recibe una respuesta en tu idioma, con las fuentes citadas y enlazadas.

<p>
  <img alt="Python" src="https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white" />
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-SSE-009688?logo=fastapi&logoColor=white" />
  <img alt="Vue 3" src="https://img.shields.io/badge/Vue-3-42B883?logo=vuedotjs&logoColor=white" />
  <img alt="Ollama" src="https://img.shields.io/badge/Ollama-local-000000?logo=ollama&logoColor=white" />
  <img alt="License" src="https://img.shields.io/badge/License-MIT-C6F04E" />
</p>

</div>

---

<div align="center">
  <img src="docs/screenshots/chat-dark.png" alt="Conversación con panel de fuentes" width="900" />
</div>

> **Regla de oro:** en documentación técnica sobre hardware, una alucinación es peor que un "no lo encuentro" — alguien podría quemar un pin del GPIO. Si el contexto recuperado no contiene la respuesta, el asistente lo dice en vez de inventársela.

---

## ✦ Qué es

Un ChatGPT especializado en el [Flipper Zero](https://flipperzero.one): Sub-GHz, RFID (125 kHz), NFC, Infrarrojos, iButton, GPIO, BadUSB y desarrollo de firmware (FBT, FAP). Toda respuesta se construye **solo** a partir de la documentación oficial y comunitaria indexada, y cada afirmación va acompañada de la fuente exacta de donde sale.

Ejemplos de lo que puedes preguntar:

- *¿Cómo clono una tarjeta RFID de 125 kHz?*
- *¿Qué pines del GPIO uso para conectar un NRF24?*
- *¿Qué diferencia hay entre Read y Read RAW en Sub-GHz?*
- *¿Cómo se estructura un fichero `.sub`?*
- *How do I compile an app with FBT?*

## ✦ Características

- **Multilingüe de verdad.** Los documentos están en inglés y las preguntas llegan en español/catalán; los embeddings `bge-m3` alinean ambos espacios (coseno 0.96 entre la misma frase en dos idiomas).
- **Búsqueda híbrida.** Recuperación densa + BM25 fusionadas con Reciprocal Rank Fusion, para clavar tanto el lenguaje natural como identificadores exactos (`CC1101`, `PA7`, `.sub`, `MIFARE Classic`).
- **RAG transparente.** El panel lateral muestra los fragmentos recuperados con su score **antes** de que empiece a escribir la respuesta; los marcadores `[1]`, `[2]` de la respuesta son clicables y resaltan la fuente.
- **Streaming real** por Server-Sent Events, token a token.
- **Interfaz estilo ChatGPT** con historial de chats, tema claro/oscuro e identidad propia del Flipper.
- **100 % local.** Ni una llamada a la nube: el modelo corre en tu máquina con Ollama.

<div align="center">
  <img src="docs/screenshots/empty-dark.png" alt="Modo oscuro" width="49%" />
  <img src="docs/screenshots/empty-light.png" alt="Modo claro" width="49%" />
</div>

## ✦ Arquitectura

```
                        ┌──────────────────────────────────────────────┐
  flipperdevices/docs   │                  INGESTA                       │
  flipperzero-firmware  │  loader   limpia MkDocs (frontmatter, Jinja,   │
  awesome-flipperzero   │  ──────►  HTML, imágenes); conserva código     │
                        │           y tablas                             │
                        │  chunker  troceo por jerarquía de headers      │
                        │  ──────►  + breadcrumb: [Sub-GHz > Read RAW]    │
                        │  index    bge-m3 (1024-d) → índice NumPy .npz   │
                        └────────────────────────┬───────────────────────┘
  pregunta ES/CA/EN                              ▼
       │             ┌──────────────────────────────────────────────┐
       ▼             │                RECUPERACIÓN                     │
  reescritura de     │   denso (coseno, top-20) ─┐                     │
  seguimientos ────► │                           ├─ RRF (k=60) → top 6 │
  (1 llamada al LLM) │   BM25 léxico   top-20 ───┘                     │
                     └───────────────────────────┬──────────────────┘
                                                 │  event: sources (SSE)
                                                 ▼
                     ┌──────────────────────────────────────────────┐
                     │  prompt   contexto numerado [1]..[6]           │
                     │  ──────►  qwen2.5:7b-instruct (streaming)      │
                     │           event: token · event: done          │
                     └──────────────────────────────────────────────┘
```

## ✦ Cómo lo construí

Lo levanté de abajo hacia arriba, validando cada capa por CLI antes de montar la siguiente — porque en un RAG, si la recuperación es mala, el LLM no lo arregla.

1. **Ingesta primero.** Escribí el `loader` y el `chunker` y volqué los chunks a JSON para **inspeccionarlos a ojo**. Ahí es donde se gana o se pierde el proyecto: descubrí que un `#` dentro de un bloque de bash se colaba como header, que el solapamiento partía bloques de código por la mitad y que el README de *awesome* metía HTML crudo de badges. Todo eso se arregla antes de embeber nada.
2. **Embeddings y el índice.** Cliente mínimo de Ollama (`embed` + `chat_stream`, sin SDK) y un índice vectorial en NumPy persistido en `.npz`. Nada de vector DB: son ~530 chunks × 1024 floats ≈ 2 MB, cabe en RAM y el producto escalar es instantáneo.
3. **Recuperación híbrida.** Denso + BM25 + RRF, con un tokenizador que preserva `cc1101` o `.sub` como un solo token. Antes de tocar el LLM validé 10 consultas reales por CLI: preguntas en español recuperando docs en inglés, e identificadores exactos que solo BM25 encuentra.
4. **API y prompt.** FastAPI con SSE que emite las fuentes en cuanto termina de recuperar (~200 ms) y luego los tokens; el prompt del sistema obliga a citar y a rechazar lo que esté fuera de la documentación.
5. **Frontend.** Una SPA en Vue 3 con streaming parseado a mano sobre `fetch` + `ReadableStream`, y una interfaz estilo ChatGPT: historial de chats en `localStorage`, tema claro/oscuro y un panel de fuentes plegable.

Sin LangChain ni LlamaIndex: el RAG está escrito a mano en ~400 líneas, precisamente para que se vea lo que hace por dentro.

### Decisiones de diseño

- **Embeddings multilingües y no monolingües.** Con `nomic-embed-text` o `ada-002` la pregunta en español y el documento en inglés caen en espacios distintos y el recall se hunde. `bge-m3` los alinea.
- **Híbrido y no solo vectorial.** Los embeddings densos son malos con literales tipo `CC1101` o `PA7`; BM25 los clava. RRF combina ambos rankings sin calibrar pesos.
- **Chunking consciente de la jerarquía.** Prependo la ruta de headers a cada fragmento (`[Sub-GHz > Reading > Read RAW]`) para que el embedding sepa de qué habla aunque el texto sea "pulsa OK para guardar". Es la mejora de calidad más barata del proyecto.
- **NumPy y no una vector DB.** La interfaz de `store.py` (`add`/`search`/`save`/`load`) está aislada para poder cambiar a Qdrant si el corpus creciera dos órdenes de magnitud — pero a esta escala, montar un servicio aparte sería resolver un problema que no existe.

## ✦ Arranque rápido

Requiere [Docker](https://docs.docker.com/get-docker/) con el plugin `compose`.

```bash
cp .env.example .env
docker compose up -d ollama      # 1. levanta Ollama
./setup.sh                       # 2. modelos + corpus + índice (Windows: .\setup.ps1)
docker compose up -d             # 3. backend + frontend
```

Abre **http://localhost:5180**.

<details>
<summary>Desarrollo local sin Docker</summary>

```bash
# con Ollama corriendo (ollama serve)
ollama pull bge-m3 && ollama pull qwen2.5:7b-instruct

cd backend
python -m venv .venv && . .venv/Scripts/activate   # Linux/Mac: . .venv/bin/activate
pip install -r requirements.txt

# corpus
cd data/corpus
git clone --depth 1 https://github.com/flipperdevices/docs
git clone --depth 1 https://github.com/flipperdevices/flipperzero-firmware
git clone --depth 1 https://github.com/djsime1/awesome-flipperzero
cd ../..

python -m ingest.build_index               # construye el índice
python -m rag.retriever "125 kHz card"     # valida la recuperación por CLI
uvicorn main:app --port 8600

# en otra terminal
cd frontend && npm install && npm run dev
```
</details>

## ✦ API

| Endpoint | Descripción |
|---|---|
| `POST /api/chat` | SSE: emite `sources` → `token`* → `done` (o `error`). |
| `GET /api/health` | Estado de Ollama, modelos, nº de chunks y fecha del índice. |
| `GET /api/stats` | Chunks por fuente. |

Validación de la recuperación por CLI, sin levantar nada:

```bash
python -m rag.retriever "¿Cómo se estructura un fichero .sub?"
```

## ✦ Stack

| Capa | Elección |
|---|---|
| Backend | Python 3.11+, FastAPI, uvicorn |
| LLM | Ollama local — `qwen2.5:7b-instruct` |
| Embeddings | Ollama — `bge-m3` (1024-d, multilingüe) |
| Índice vectorial | NumPy en memoria, persistido en `.npz` |
| Búsqueda léxica | `rank_bm25` |
| Frontend | Vue 3 (`<script setup>`) + Vite |
| Markdown | `markdown-it` + `highlight.js` |
| Deploy | docker-compose (ollama · backend · frontend) |

## ✦ Requisitos de hardware

- `qwen2.5:7b-instruct`: ~6 GB de VRAM (o CPU, más lento). `bge-m3` suma ~1.2 GB.
- Alternativa ligera: `CHAT_MODEL=qwen2.5:3b-instruct` en `.env` (~3 GB VRAM).
- La construcción del índice completo tarda ~30 s con GPU.

## ✦ Estructura

```
the-flipper-assistant/
├── docker-compose.yml        setup.sh / setup.ps1
├── backend/
│   ├── config.py             todo overrideable por env vars
│   ├── main.py               FastAPI + SSE
│   ├── ingest/               loader · chunker · build_index
│   ├── rag/                  store (NumPy) · retriever (híbrido+RRF) · prompt
│   └── llm/ollama.py         cliente embed() + chat_stream()
└── frontend/
    └── src/
        ├── composables/useChat.js   conversaciones (localStorage) + streaming SSE
        └── components/              Sidebar · ChatMessage · SourceCard · SourcesPanel · EmptyState
```

## ✦ Licencia

[MIT](LICENSE) © Roger Malgrat González

<div align="center"><sub>Construido con 🧡 para la comunidad del Flipper Zero.</sub></div>
