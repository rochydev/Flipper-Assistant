<script setup>
import flipperLogo from '../assets/logo.png'

defineProps({
  stats: { type: Object, default: null },
  health: { type: Object, default: null },
})
const emit = defineEmits(['ask'])

const EXAMPLES = [
  '¿Cómo clono una tarjeta RFID de 125 kHz?',
  '¿Qué pines del GPIO uso para conectar un NRF24?',
  '¿Diferencia entre Read y Read RAW en Sub-GHz?',
  'How do I compile an app with FBT?',
]
</script>

<template>
  <div class="empty">
    <img class="logo" :src="flipperLogo" alt="Flipper Zero" />
    <h1>¿En qué te ayudo con tu Flipper Zero?</h1>
    <p class="sub">
      Pregunta en español, catalán o inglés. Respondo con la documentación oficial
      y comunitaria, citando las fuentes.
    </p>

    <div class="examples">
      <button v-for="q in EXAMPLES" :key="q" class="example" @click="emit('ask', q)">
        <span>{{ q }}</span>
      </button>
    </div>

    <div class="foot" v-if="stats?.total">
      <span class="dot" :class="health?.ollama === 'ok' ? 'ok' : 'bad'"></span>
      {{ stats.total.toLocaleString('es') }} fragmentos indexados de
      {{ Object.keys(stats.by_source).length }} fuentes
      <template v-if="health?.missing_models?.length">
        · <span class="warn">falta {{ health.missing_models.join(', ') }}</span>
      </template>
    </div>
  </div>
</template>

<style scoped>
.empty {
  max-width: 640px;
  margin: 0 auto;
  min-height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  padding: 40px 24px;
}
.logo {
  width: 96px;
  height: 96px;
  object-fit: contain;
  margin-bottom: 18px;
  filter: drop-shadow(0 0 24px var(--accent-soft));
}
h1 {
  font-size: 26px;
  font-weight: 600;
  letter-spacing: -0.01em;
}
.sub {
  color: var(--muted);
  font-size: 15px;
  margin-top: 12px;
  max-width: 480px;
  line-height: 1.6;
}
.examples {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
  margin-top: 32px;
  width: 100%;
}
.example {
  display: flex;
  align-items: center;
  gap: 10px;
  text-align: left;
  padding: 14px 16px;
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  font-size: 13.5px;
  color: var(--text-soft);
  transition: all 0.14s;
}
.example:hover {
  border-color: var(--border-strong);
  background: var(--surface);
  transform: translateY(-1px);
  box-shadow: var(--shadow);
}
.foot {
  display: flex;
  align-items: center;
  gap: 7px;
  margin-top: 34px;
  font-size: 12.5px;
  color: var(--muted);
}
.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}
.dot.ok {
  background: #16a34a;
}
.dot.bad {
  background: var(--danger);
}
.warn {
  color: var(--accent);
}
@media (max-width: 560px) {
  .examples {
    grid-template-columns: 1fr;
  }
}
</style>
