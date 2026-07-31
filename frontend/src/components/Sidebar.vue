<script setup>
import { computed } from 'vue'
import flipperLogo from '../assets/logo.png'

const props = defineProps({
  conversations: { type: Array, default: () => [] },
  activeId: { type: String, default: null },
  theme: { type: String, default: 'light' },
})
const emit = defineEmits(['new', 'select', 'delete', 'toggle-theme', 'collapse'])

const sorted = computed(() =>
  [...props.conversations].sort((a, b) => b.createdAt - a.createdAt)
)
</script>

<template>
  <aside class="sidebar">
    <div class="top">
      <div class="brand">
        <img class="logo" :src="flipperLogo" alt="Flipper Zero" />
        <span class="brand-name">Flipper Assistant</span>
      </div>
      <button class="icon-btn" title="Ocultar barra" @click="emit('collapse')">«</button>
    </div>

    <button class="new-chat" @click="emit('new')">
      <span class="plus">+</span> Nuevo chat
    </button>

    <nav class="list">
      <p class="list-label">Chats</p>
      <button
        v-for="c in sorted"
        :key="c.id"
        class="chat-item"
        :class="{ active: c.id === activeId }"
        @click="emit('select', c.id)"
      >
        <span class="chat-title">{{ c.title || 'Nuevo chat' }}</span>
        <span class="del" title="Eliminar" @click.stop="emit('delete', c.id)">✕</span>
      </button>
    </nav>

    <div class="bottom">
      <div class="theme-row">
        <span class="theme-label">{{ theme === 'dark' ? 'Modo oscuro' : 'Modo claro' }}</span>
        <button
          class="switch"
          :class="{ on: theme === 'dark' }"
          role="switch"
          :aria-checked="theme === 'dark'"
          aria-label="Cambiar tema"
          @click="emit('toggle-theme')"
        >
          <span class="knob">
            <span class="knob-ico">{{ theme === 'dark' ? '☾' : '☀' }}</span>
          </span>
        </button>
      </div>
    </div>
  </aside>
</template>

<style scoped>
.sidebar {
  width: var(--sidebar-w);
  height: 100vh;
  background: var(--sidebar);
  border-right: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  padding: 10px;
  gap: 8px;
}
.top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 4px 6px;
}
.brand {
  display: flex;
  align-items: center;
  gap: 9px;
  font-weight: 600;
  font-size: 14px;
}
.logo {
  height: 30px;
  width: 30px;
  object-fit: contain;
  border-radius: 6px;
}
.icon-btn {
  color: var(--muted);
  font-size: 16px;
  width: 28px;
  height: 28px;
  border-radius: var(--radius-sm);
}
.icon-btn:hover {
  background: var(--sidebar-hover);
  color: var(--text);
}
.new-chat {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  padding: 10px 12px;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  font-size: 14px;
  font-weight: 500;
  transition: background 0.12s;
}
.new-chat:hover {
  background: var(--sidebar-hover);
}
.plus {
  font-size: 17px;
  color: var(--accent);
}
.list {
  flex: 1;
  overflow-y: auto;
  margin-top: 6px;
}
.list-label {
  font-size: 11px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--muted);
  padding: 6px 8px;
}
.chat-item {
  display: flex;
  align-items: center;
  gap: 6px;
  width: 100%;
  text-align: left;
  padding: 9px 10px;
  border-radius: var(--radius-sm);
  font-size: 14px;
  color: var(--text-soft);
  transition: background 0.12s;
}
.chat-item:hover {
  background: var(--sidebar-hover);
}
.chat-item.active {
  background: var(--sidebar-active);
  color: var(--text);
}
.chat-title {
  flex: 1;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.del {
  opacity: 0;
  color: var(--muted);
  font-size: 12px;
  padding: 2px 4px;
  border-radius: 4px;
}
.chat-item:hover .del {
  opacity: 1;
}
.del:hover {
  color: var(--danger);
}
.bottom {
  border-top: 1px solid var(--border);
  padding-top: 8px;
}
.theme-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 6px 12px;
}
.theme-label {
  font-size: 14px;
  color: var(--text-soft);
}
/* switch estilo macOS: pista pill + perilla deslizante */
.switch {
  position: relative;
  flex: 0 0 auto;
  width: 46px;
  height: 26px;
  border-radius: 13px;
  background: var(--border-strong);
  transition: background 0.28s cubic-bezier(0.4, 0, 0.2, 1);
}
.switch.on {
  background: var(--accent);
}
.knob {
  position: absolute;
  top: 3px;
  left: 3px;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: #fff;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.35), 0 0 1px rgba(0, 0, 0, 0.4);
  display: grid;
  place-items: center;
  transition: transform 0.28s cubic-bezier(0.4, 0, 0.2, 1);
}
.switch.on .knob {
  transform: translateX(20px);
}
.knob-ico {
  font-size: 12px;
  line-height: 1;
  color: #f5a623;
}
.switch.on .knob-ico {
  color: var(--accent);
}
</style>
