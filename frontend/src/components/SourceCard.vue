<script setup>
defineProps({
  source: { type: Object, required: true },
  index: { type: Number, default: 0 },
  highlighted: { type: Boolean, default: false },
})

const SOURCE_LABELS = {
  'flipper-docs': 'docs',
  'flipperzero-firmware': 'firmware',
  'awesome-flipperzero': 'awesome',
}
</script>

<template>
  <article
    class="card"
    :class="{ highlighted }"
    :style="{ animationDelay: `${index * 60}ms` }"
    :id="`source-${source.n}`"
  >
    <header>
      <span class="n">{{ source.n }}</span>
      <span class="title">{{ source.title }}</span>
      <span class="score" :title="`RRF ${source.score} · coseno ${source.dense_score}`">
        {{ (source.dense_score ?? 0).toFixed(2) }}
      </span>
    </header>
    <nav class="crumb" v-if="source.breadcrumb.length">
      <template v-for="(c, i) in source.breadcrumb" :key="i">
        <span v-if="i" class="sep">›</span>{{ c }}
      </template>
    </nav>
    <p class="snippet">{{ source.snippet }}…</p>
    <div class="foot">
      <span class="badge">{{ SOURCE_LABELS[source.source] || source.source }}</span>
      <a :href="source.url" target="_blank" rel="noopener">Abrir ↗</a>
    </div>
  </article>
</template>

<style scoped>
.card {
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 12px;
  animation: fade-up 0.2s ease-out backwards;
  transition: box-shadow 0.12s, border-color 0.12s;
}
.card:hover {
  border-color: var(--border-strong);
  box-shadow: var(--shadow);
}
.card.highlighted {
  animation: flash 1.6s ease-out;
  border-color: var(--accent);
}
header {
  display: flex;
  align-items: center;
  gap: 8px;
}
.n {
  flex: 0 0 20px;
  width: 20px;
  height: 20px;
  border-radius: 5px;
  background: var(--accent-soft);
  color: var(--accent);
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 600;
  display: grid;
  place-items: center;
}
.title {
  flex: 1;
  font-weight: 600;
  font-size: 13.5px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.score {
  color: var(--muted);
  font-family: var(--font-mono);
  font-size: 11px;
}
.crumb {
  margin-top: 6px;
  font-size: 11.5px;
  color: var(--muted);
  line-height: 1.4;
}
.sep {
  margin: 0 4px;
  color: var(--border-strong);
}
.snippet {
  margin-top: 7px;
  font-size: 12.5px;
  color: var(--text-soft);
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 9px;
}
.badge {
  font-family: var(--font-mono);
  font-size: 10.5px;
  color: var(--muted);
  background: var(--surface);
  border: 1px solid var(--border);
  padding: 1px 7px;
  border-radius: 5px;
}
.foot a {
  font-size: 12px;
}
</style>
