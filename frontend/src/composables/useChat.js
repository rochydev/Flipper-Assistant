// Estado global de la app: conversaciones persistidas + streaming SSE.
// El historial de chats vive en localStorage (el backend re-recupera en cada
// turno y no guarda sesiones), igual que haría cualquier frontend de chat.
import { computed, reactive, ref, watch } from 'vue'

const STORE_KEY = 'flipper-conversations'
const ACTIVE_KEY = 'flipper-active-id'

export const ERROR_HINTS = {
  ollama_down: {
    title: 'Ollama no responde',
    hint: 'Arranca el servicio con `ollama serve` (o abre la app de Ollama) y reintenta.',
  },
  model_missing: {
    title: 'Modelo no descargado',
    hint: 'Descárgalo con `ollama pull qwen2.5:7b-instruct` y reintenta.',
  },
  no_index: {
    title: 'Índice sin construir',
    hint: 'Constrúyelo con `python -m ingest.build_index` desde backend/ y reinicia el backend.',
  },
  backend_down: {
    title: 'Sin conexión con el backend',
    hint: 'Arranca la API con `uvicorn main:app --port 8600` desde backend/.',
  },
}

const uid = () =>
  (crypto.randomUUID && crypto.randomUUID()) ||
  `c_${Date.now()}_${Math.random().toString(36).slice(2)}`

function load() {
  try {
    const raw = JSON.parse(localStorage.getItem(STORE_KEY) || '[]')
    if (Array.isArray(raw) && raw.length) return raw
  } catch {}
  return []
}

// Estado compartido (singleton entre componentes)
const conversations = reactive(load())
const activeId = ref(localStorage.getItem(ACTIVE_KEY) || null)
const streaming = ref(false)
const stats = ref(null)
const health = ref(null)

if (!conversations.length) newConversation()
else if (!conversations.find((c) => c.id === activeId.value))
  activeId.value = conversations[0].id

function persist() {
  localStorage.setItem(STORE_KEY, JSON.stringify(conversations))
  if (activeId.value) localStorage.setItem(ACTIVE_KEY, activeId.value)
}
watch(activeId, persist)

function newConversation() {
  const conv = { id: uid(), title: 'Nuevo chat', messages: [], createdAt: Date.now() }
  conversations.unshift(conv)
  activeId.value = conv.id
  persist()
  return conv
}

function selectConversation(id) {
  activeId.value = id
}

function deleteConversation(id) {
  const i = conversations.findIndex((c) => c.id === id)
  if (i === -1) return
  conversations.splice(i, 1)
  if (!conversations.length) newConversation()
  else if (activeId.value === id) activeId.value = conversations[0].id
  persist()
}

export function useChat() {
  const active = computed(() => conversations.find((c) => c.id === activeId.value) || null)
  const messages = computed(() => active.value?.messages || [])

  const lastSources = computed(() => {
    const msgs = messages.value
    for (let i = msgs.length - 1; i >= 0; i--) {
      if (msgs[i].role === 'assistant' && msgs[i].sources?.length) return msgs[i].sources
    }
    return []
  })

  const lastQuery = computed(() => {
    const msgs = messages.value
    for (let i = msgs.length - 1; i >= 0; i--) {
      if (msgs[i].query) return msgs[i].query
    }
    return null
  })

  const lastRetrievalMs = computed(() => {
    const msgs = messages.value
    for (let i = msgs.length - 1; i >= 0; i--) {
      if (msgs[i].meta?.retrieval_ms != null) return msgs[i].meta.retrieval_ms
    }
    return null
  })

  async function loadMeta() {
    try {
      const [s, h] = await Promise.all([
        fetch('/api/stats').then((r) => r.json()),
        fetch('/api/health').then((r) => r.json()),
      ])
      stats.value = s
      health.value = h
    } catch {
      health.value = { ollama: 'unknown' }
    }
  }

  async function send(text) {
    const content = (text || '').trim()
    if (!content || streaming.value) return
    const conv = active.value || newConversation()

    if (!conv.messages.length) conv.title = content.slice(0, 48)

    conv.messages.push({ role: 'user', content })
    const reply = reactive({
      role: 'assistant',
      content: '',
      sources: [],
      done: false,
      error: null,
      meta: null,
      query: null,
    })
    conv.messages.push(reply)
    streaming.value = true
    persist()

    const history = conv.messages
      .filter((m) => m !== reply && !m.error)
      .map((m) => ({ role: m.role, content: m.content }))

    try {
      const resp = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ messages: history }),
      })
      if (!resp.ok || !resp.body) throw new Error(`HTTP ${resp.status}`)

      const reader = resp.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''
      for (;;) {
        const { done, value } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })
        let sep
        while ((sep = buffer.indexOf('\n\n')) !== -1) {
          const raw = buffer.slice(0, sep)
          buffer = buffer.slice(sep + 2)
          let event = 'message'
          let data = ''
          for (const line of raw.split('\n')) {
            if (line.startsWith('event: ')) event = line.slice(7).trim()
            else if (line.startsWith('data: ')) data += line.slice(6)
          }
          if (data) handleEvent(reply, event, JSON.parse(data))
        }
      }
      if (!reply.done && !reply.error)
        reply.error = { code: 'backend_down', message: 'La conexión se cortó a mitad de respuesta.' }
    } catch (e) {
      reply.error = { code: 'backend_down', message: String(e.message || e) }
    } finally {
      streaming.value = false
      persist()
    }
  }

  function handleEvent(reply, event, payload) {
    switch (event) {
      case 'sources':
        reply.sources = payload.sources
        reply.query = payload.query
        break
      case 'token':
        reply.content += payload.delta
        break
      case 'done':
        reply.done = true
        reply.meta = payload
        break
      case 'error':
        reply.error = payload
        break
    }
  }

  return {
    conversations,
    activeId,
    active,
    messages,
    streaming,
    stats,
    health,
    lastSources,
    lastQuery,
    lastRetrievalMs,
    send,
    loadMeta,
    newConversation,
    selectConversation,
    deleteConversation,
  }
}
