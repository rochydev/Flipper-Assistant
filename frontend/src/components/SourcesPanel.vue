<script setup>
import SourceCard from './SourceCard.vue'

defineProps({
  open: { type: Boolean, default: false },
  sources: { type: Array, default: () => [] },
  query: { type: String, default: null },
  highlightedN: { type: Number, default: 0 },
  retrievalMs: { type: Number, default: null },
})
const emit = defineEmits(['close'])
</script>

<template>
  <transition name="drawer">
    <aside v-if="open" class="panel">
      <header class="head">
        <div class="head-title">
          <h2>Fuentes recuperadas</h2>
          <span v-if="retrievalMs != null" class="ms">{{ retrievalMs }}ms</span>
        </div>
        <button class="close" title="Cerrar" @click="emit('close')">✕</button>
      </header>

      <p class="explain">
        Búsqueda híbrida denso + BM25 con fusión RRF. Estos son los fragmentos
        que el modelo recibió como contexto.
      </p>
      <p v-if="query" class="query">
        <span class="q-label">Consulta:</span> {{ query }}
      </p>

      <div v-if="sources.length" class="cards">
        <SourceCard
          v-for="(s, i) in sources"
          :key="s.n"
          :source="s"
          :index="i"
          :highlighted="s.n === highlightedN"
        />
      </div>
      <p v-else class="empty">
        Aún no hay recuperación. Las fuentes aparecerán aquí en cuanto envíes una
        pregunta, antes del primer token de la respuesta.
      </p>
    </aside>
  </transition>
</template>

<style scoped>
.panel {
  width: 380px;
  flex: 0 0 380px;
  height: 100vh;
  background: var(--sidebar);
  border-left: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
.head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 18px 12px;
}
.head-title {
  display: flex;
  align-items: baseline;
  gap: 10px;
}
h2 {
  font-size: 15px;
  font-weight: 600;
}
.ms {
  font-family: var(--font-mono);
  font-size: 11px;
  color: var(--accent);
}
.close {
  color: var(--muted);
  width: 28px;
  height: 28px;
  border-radius: var(--radius-sm);
  font-size: 14px;
}
.close:hover {
  background: var(--sidebar-hover);
  color: var(--text);
}
.explain {
  padding: 0 18px;
  font-size: 12.5px;
  color: var(--muted);
  line-height: 1.5;
}
.query {
  margin: 10px 18px 0;
  padding: 8px 10px;
  background: var(--surface);
  border-radius: var(--radius-sm);
  font-size: 12.5px;
  color: var(--text-soft);
}
.q-label {
  color: var(--muted);
}
.cards {
  flex: 1;
  overflow-y: auto;
  padding: 14px 18px 20px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.empty {
  padding: 20px 18px;
  color: var(--muted);
  font-size: 13px;
  line-height: 1.6;
}

.drawer-enter-active,
.drawer-leave-active {
  transition: margin-right 0.22s ease, opacity 0.22s ease;
}
.drawer-enter-from,
.drawer-leave-to {
  margin-right: -380px;
  opacity: 0.4;
}

@media (max-width: 1100px) {
  .panel {
    position: fixed;
    right: 0;
    top: 0;
    z-index: 50;
    box-shadow: var(--shadow);
  }
}
</style>
