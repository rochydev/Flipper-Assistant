<script setup>
import { computed, onMounted, onUpdated, ref } from 'vue'
import MarkdownIt from 'markdown-it'
import hljs from 'highlight.js'
import flipperLogo from '../assets/logo.png'
import { ERROR_HINTS } from '../composables/useChat.js'

const props = defineProps({
  message: { type: Object, required: true },
  streaming: { type: Boolean, default: false },
})
const emit = defineEmits(['cite-click'])

const md = new MarkdownIt({
  linkify: true,
  highlight(str, lang) {
    if (lang && hljs.getLanguage(lang)) {
      try {
        return hljs.highlight(str, { language: lang }).value
      } catch {}
    }
    return ''
  },
})

function injectCitations(html) {
  const parts = html.split(/(<pre[\s\S]*?<\/pre>|<code[\s\S]*?<\/code>)/g)
  return parts
    .map((part, i) =>
      i % 2 === 1
        ? part
        : part.replace(
            /\[(\d{1,2})\]/g,
            '<button class="cite" data-n="$1" title="Ver fuente $1">$1</button>'
          )
    )
    .join('')
}

const rendered = computed(() => injectCitations(md.render(props.message.content || '')))

const errorInfo = computed(() => {
  if (!props.message.error) return null
  const known = ERROR_HINTS[props.message.error.code]
  return {
    title: known?.title || 'Error',
    hint: known?.hint || '',
    detail: props.message.error.message,
  }
})

const body = ref(null)
const copied = ref(false)

function onBodyClick(e) {
  const btn = e.target.closest('button.cite')
  if (btn) emit('cite-click', Number(btn.dataset.n))
}

async function copyAnswer() {
  try {
    await navigator.clipboard.writeText(props.message.content)
    copied.value = true
    setTimeout(() => (copied.value = false), 1400)
  } catch {}
}

function decorateCodeBlocks() {
  if (!body.value) return
  for (const pre of body.value.querySelectorAll('pre:not([data-copy])')) {
    pre.dataset.copy = '1'
    const btn = document.createElement('button')
    btn.className = 'code-copy'
    btn.textContent = 'Copiar'
    btn.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(pre.querySelector('code')?.innerText ?? pre.innerText)
        btn.textContent = 'Copiado ✓'
        setTimeout(() => (btn.textContent = 'Copiar'), 1400)
      } catch {}
    })
    pre.appendChild(btn)
  }
}
onMounted(decorateCodeBlocks)
onUpdated(decorateCodeBlocks)
</script>

<template>
  <div class="row" :class="message.role">
    <!-- usuario: burbuja alineada a la derecha -->
    <template v-if="message.role === 'user'">
      <div class="user-bubble">{{ message.content }}</div>
    </template>

    <!-- asistente: avatar + contenido a ancho completo -->
    <template v-else>
      <img class="avatar" :src="flipperLogo" alt="Flipper" />
      <div class="assistant">
        <div
          v-if="message.content"
          ref="body"
          class="md"
          v-html="rendered"
          @click="onBodyClick"
        ></div>
        <div v-if="streaming && !message.content" class="thinking">
          <span class="loader">
            <span class="dot"></span><span class="dot"></span><span class="dot"></span>
          </span>
          <span class="thinking-label">
            {{ message.sources?.length ? 'Generando respuesta' : 'Recuperando fuentes' }}
          </span>
        </div>
        <span v-if="streaming && message.content" class="cursor"></span>

        <div v-if="errorInfo" class="error">
          <p class="err-title">⚠ {{ errorInfo.title }}</p>
          <p class="err-detail">{{ errorInfo.detail }}</p>
          <p
            v-if="errorInfo.hint"
            class="err-hint"
            v-html="errorInfo.hint.replace(/`([^`]+)`/g, '<code>$1</code>')"
          ></p>
        </div>

        <div v-if="message.done" class="actions">
          <button class="act" @click="copyAnswer">
            {{ copied ? 'Copiado ✓' : '⧉ Copiar' }}
          </button>
          <button
            v-if="message.sources?.length"
            class="act"
            @click="emit('cite-click', 0)"
          >
            ◫ {{ message.sources.length }} fuentes
          </button>
          <span v-if="message.meta" class="meta">
            {{ (message.meta.latency_ms / 1000).toFixed(1) }}s · retrieval {{ message.meta.retrieval_ms }}ms
          </span>
        </div>
      </div>
    </template>
  </div>
</template>

<style scoped>
.row {
  display: flex;
  gap: 14px;
  margin: 0 auto;
  max-width: 760px;
  padding: 14px 0;
  animation: fade-up 0.2s ease-out;
}
.row.user {
  justify-content: flex-end;
}
.user-bubble {
  background: var(--user-bubble);
  padding: 10px 16px;
  border-radius: 20px;
  max-width: 75%;
  white-space: pre-wrap;
  word-wrap: break-word;
}
.avatar {
  flex: 0 0 30px;
  width: 30px;
  height: 30px;
  border-radius: 50%;
  object-fit: cover;
  background: #0a0a0a;
  border: 1px solid var(--border);
  margin-top: 2px;
}
.assistant {
  flex: 1;
  min-width: 0;
  padding-top: 3px;
}
.thinking {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 2px 0;
}
.loader {
  display: inline-flex;
  gap: 4px;
}
.loader .dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--accent);
  animation: dot-bounce 1.2s ease-in-out infinite;
}
.loader .dot:nth-child(2) {
  animation-delay: 0.15s;
}
.loader .dot:nth-child(3) {
  animation-delay: 0.3s;
}
.thinking-label {
  color: var(--muted);
  font-size: 14px;
  animation: label-pulse 1.6s ease-in-out infinite;
}
@keyframes dot-bounce {
  0%, 60%, 100% {
    transform: translateY(0);
    opacity: 0.4;
  }
  30% {
    transform: translateY(-6px);
    opacity: 1;
  }
}
@keyframes label-pulse {
  0%, 100% { opacity: 0.55; }
  50% { opacity: 1; }
}
.cursor {
  display: inline-block;
  width: 8px;
  height: 15px;
  margin-left: 1px;
  vertical-align: text-bottom;
  background: var(--accent);
  animation: blink 0.9s steps(1) infinite;
}
.error {
  border: 1px solid color-mix(in srgb, var(--danger) 40%, transparent);
  background: color-mix(in srgb, var(--danger) 8%, transparent);
  border-radius: var(--radius-sm);
  padding: 12px 14px;
}
.err-title {
  color: var(--danger);
  font-weight: 600;
}
.err-detail {
  color: var(--muted);
  font-size: 13px;
  margin-top: 4px;
  word-break: break-word;
}
.err-hint {
  margin-top: 6px;
  font-size: 14px;
}
.err-hint :deep(code) {
  background: var(--code-bg);
  padding: 1px 5px;
  border-radius: 4px;
  font-size: 13px;
}
.actions {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 10px;
}
.act {
  color: var(--muted);
  font-size: 13px;
  padding: 4px 8px;
  border-radius: var(--radius-sm);
  transition: all 0.12s;
}
.act:hover {
  background: var(--surface);
  color: var(--text);
}
.meta {
  color: var(--muted);
  font-size: 12px;
  margin-left: auto;
}

/* --- markdown --- */
.md :deep(p) {
  margin: 0 0 12px;
}
.md :deep(p:last-child) {
  margin-bottom: 0;
}
.md :deep(h1),
.md :deep(h2),
.md :deep(h3) {
  margin: 18px 0 8px;
  font-weight: 600;
  line-height: 1.3;
}
.md :deep(h1) { font-size: 20px; }
.md :deep(h2) { font-size: 18px; }
.md :deep(h3) { font-size: 16px; }
.md :deep(ul),
.md :deep(ol) {
  margin: 0 0 12px;
  padding-left: 24px;
}
.md :deep(li) {
  margin: 4px 0;
}
.md :deep(code) {
  background: var(--code-bg);
  padding: 1.5px 5px;
  border-radius: 5px;
  font-size: 13.5px;
}
.md :deep(pre) {
  position: relative;
  background: var(--code-bg);
  border: 1px solid var(--border);
  padding: 14px 16px;
  margin: 0 0 14px;
  overflow-x: auto;
  border-radius: var(--radius-sm);
}
.md :deep(pre code) {
  background: none;
  padding: 0;
  font-size: 13px;
  line-height: 1.55;
}
.md :deep(table) {
  border-collapse: collapse;
  margin: 0 0 14px;
  font-size: 14px;
  display: block;
  overflow-x: auto;
}
.md :deep(th),
.md :deep(td) {
  border: 1px solid var(--border);
  padding: 6px 12px;
  text-align: left;
}
.md :deep(th) {
  background: var(--surface);
  font-weight: 600;
}
.md :deep(blockquote) {
  border-left: 3px solid var(--border-strong);
  padding-left: 14px;
  color: var(--muted);
  margin: 0 0 12px;
}
.md :deep(button.cite) {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 18px;
  height: 18px;
  padding: 0 5px;
  margin: 0 1px;
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 600;
  line-height: 1;
  color: var(--accent);
  background: var(--accent-soft);
  border-radius: 5px;
  vertical-align: 1px;
  transition: all 0.12s;
}
.md :deep(button.cite:hover) {
  background: var(--accent);
  color: #fff;
}
.md :deep(button.code-copy) {
  position: absolute;
  top: 8px;
  right: 8px;
  background: var(--bg);
  border: 1px solid var(--border);
  color: var(--muted);
  font-size: 11px;
  padding: 3px 8px;
  border-radius: 6px;
  opacity: 0;
  transition: opacity 0.12s;
}
.md :deep(pre:hover button.code-copy) {
  opacity: 1;
}
.md :deep(button.code-copy:hover) {
  color: var(--text);
}
</style>
