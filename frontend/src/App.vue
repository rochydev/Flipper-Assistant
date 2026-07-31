<script setup>
import { nextTick, onMounted, ref, watch } from 'vue'
import { useChat } from './composables/useChat.js'
import Sidebar from './components/Sidebar.vue'
import ChatMessage from './components/ChatMessage.vue'
import SourcesPanel from './components/SourcesPanel.vue'
import EmptyState from './components/EmptyState.vue'

const {
  conversations,
  activeId,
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
} = useChat()

const input = ref('')
const scroller = ref(null)
const highlightedN = ref(0)
const sidebarOpen = ref(true)
const sourcesOpen = ref(false)
const theme = ref(document.documentElement.dataset.theme || 'light')
const autoOpened = ref(false)

onMounted(loadMeta)

watch(
  () => messages.value.map((m) => m.content + (m.sources?.length || 0)).join('|'),
  async () => {
    // abre el panel automáticamente la primera vez que llegan fuentes (transparencia RAG)
    if (!autoOpened.value && lastSources.value.length) {
      sourcesOpen.value = true
      autoOpened.value = true
    }
    await nextTick()
    if (scroller.value) scroller.value.scrollTop = scroller.value.scrollHeight
  }
)

watch(activeId, () => {
  autoOpened.value = false
  nextTick(() => scroller.value && (scroller.value.scrollTop = scroller.value.scrollHeight))
})

function submit() {
  const text = input.value
  input.value = ''
  autoResize()
  send(text)
}

function ask(q) {
  send(q)
}

function toggleTheme() {
  theme.value = theme.value === 'dark' ? 'light' : 'dark'
  document.documentElement.dataset.theme = theme.value
  localStorage.setItem('flipper-theme', theme.value)
}

function openSources(n) {
  sourcesOpen.value = true
  if (n > 0) {
    highlightedN.value = 0
    nextTick(() => {
      highlightedN.value = n
      const el = document.getElementById(`source-${n}`)
      if (el) el.scrollIntoView({ behavior: 'smooth', block: 'center' })
      setTimeout(() => (highlightedN.value = 0), 1600)
    })
  }
}

const composer = ref(null)
function autoResize() {
  const el = composer.value
  if (!el) return
  el.style.height = 'auto'
  el.style.height = Math.min(el.scrollHeight, 200) + 'px'
}
function onKeydown(e) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    submit()
  }
}
</script>

<template>
  <div class="app">
    <Sidebar
      v-if="sidebarOpen"
      :conversations="conversations"
      :active-id="activeId"
      :theme="theme"
      @new="newConversation"
      @select="selectConversation"
      @delete="deleteConversation"
      @toggle-theme="toggleTheme"
      @collapse="sidebarOpen = false"
    />

    <main class="main">
      <header class="topbar">
        <button v-if="!sidebarOpen" class="icon-btn" title="Mostrar barra" @click="sidebarOpen = true">
          ☰
        </button>
        <span class="model-tag">qwen2.5:7b-instruct</span>
        <button
          class="sources-btn"
          :class="{ on: sourcesOpen }"
          @click="sourcesOpen = !sourcesOpen"
        >
          ◫ Fuentes
          <span v-if="lastSources.length" class="count">{{ lastSources.length }}</span>
        </button>
      </header>

      <div class="scroll" ref="scroller">
        <EmptyState v-if="!messages.length" :stats="stats" :health="health" @ask="ask" />
        <div v-else class="thread">
          <ChatMessage
            v-for="(m, i) in messages"
            :key="i"
            :message="m"
            :streaming="streaming && i === messages.length - 1 && m.role === 'assistant' && !m.done && !m.error"
            @cite-click="openSources"
          />
        </div>
      </div>

      <div class="composer-wrap">
        <form class="composer" @submit.prevent="submit">
          <textarea
            ref="composer"
            v-model="input"
            rows="1"
            placeholder="Pregunta sobre Sub-GHz, RFID, NFC, GPIO, FBT…"
            :disabled="streaming"
            @input="autoResize"
            @keydown="onKeydown"
          ></textarea>
          <button class="send" type="submit" :disabled="streaming || !input.trim()" title="Enviar">
            <span v-if="streaming" class="spin">◌</span>
            <span v-else>↑</span>
          </button>
        </form>
        <p class="disclaimer">
          Puede equivocarse. Responde solo desde la documentación del Flipper Zero.
        </p>
      </div>
    </main>

    <SourcesPanel
      :open="sourcesOpen"
      :sources="lastSources"
      :query="lastQuery"
      :highlighted-n="highlightedN"
      :retrieval-ms="lastRetrievalMs"
      @close="sourcesOpen = false"
    />
  </div>
</template>

<style scoped>
.app {
  display: flex;
  height: 100vh;
  overflow: hidden;
}
.main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}
.topbar {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 16px;
  border-bottom: 1px solid var(--border);
}
.icon-btn {
  color: var(--muted);
  width: 32px;
  height: 32px;
  border-radius: var(--radius-sm);
  font-size: 16px;
}
.icon-btn:hover {
  background: var(--surface);
  color: var(--text);
}
.model-tag {
  font-family: var(--font-mono);
  font-size: 12px;
  color: var(--muted);
}
.sources-btn {
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: var(--text-soft);
  padding: 6px 12px;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  transition: all 0.12s;
}
.sources-btn:hover {
  background: var(--surface);
}
.sources-btn.on {
  border-color: var(--accent);
  color: var(--accent);
}
.count {
  font-family: var(--font-mono);
  font-size: 11px;
  background: var(--accent-soft);
  color: var(--accent);
  padding: 0 6px;
  border-radius: 8px;
}
.scroll {
  flex: 1;
  overflow-y: auto;
}
.thread {
  padding: 16px 20px 8px;
}
.composer-wrap {
  padding: 6px 20px 14px;
  max-width: 800px;
  width: 100%;
  margin: 0 auto;
}
.composer {
  display: flex;
  align-items: flex-end;
  gap: 8px;
  background: var(--composer);
  border: 1px solid var(--border);
  border-radius: 26px;
  padding: 8px 8px 8px 18px;
  transition: border-color 0.12s;
}
.composer:focus-within {
  border-color: var(--border-strong);
}
textarea {
  flex: 1;
  resize: none;
  background: none;
  border: none;
  color: var(--text);
  font-family: var(--font-ui);
  font-size: 15px;
  line-height: 1.5;
  padding: 8px 0;
  max-height: 200px;
}
textarea:focus {
  outline: none;
}
textarea:disabled {
  opacity: 0.6;
}
.send {
  flex: 0 0 36px;
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: var(--accent);
  color: #fff;
  font-size: 17px;
  display: grid;
  place-items: center;
  transition: opacity 0.12s, transform 0.12s;
}
.send:hover:not(:disabled) {
  transform: scale(1.05);
}
.send:disabled {
  background: var(--border-strong);
  cursor: not-allowed;
}
.spin {
  animation: spin 1s linear infinite;
}
@keyframes spin {
  to { transform: rotate(360deg); }
}
.disclaimer {
  text-align: center;
  font-size: 11.5px;
  color: var(--muted);
  margin-top: 8px;
}
</style>
