<script setup lang="ts">
const props = defineProps<{ source: string, event: any | null }>()

const annotated = computed(() => {
  const src = props.source || ''
  const ev = props.event
  if (!ev || !ev.evidence) return [{ text: src, mark: false }]
  try {
    const ctx = ev.evidence?.context || ''
    const text = ev.evidence?.text || ''
    if (text) {
      const idx = src.indexOf(text)
      if (idx >= 0) {
        return [
          { text: src.slice(0, idx), mark: false },
          { text: src.slice(idx, idx + text.length), mark: true },
          { text: src.slice(idx + text.length), mark: false },
        ]
      }
    }
    // fallback: highlight context if present
    if (ctx) {
      const i = src.indexOf(ctx)
      if (i >= 0) {
        return [
          { text: src.slice(0, i), mark: false },
          { text: src.slice(i, i + ctx.length), mark: true },
          { text: src.slice(i + ctx.length), mark: false },
        ]
      }
    }
  } catch (e) {}
  return [{ text: src, mark: false }]
})
</script>

<template>
  <div class="bg-white border rounded p-3">
    <div class="text-sm font-medium mb-2">Evidence</div>
    <p class="whitespace-pre-wrap text-sm leading-relaxed">
      <template v-for="(chunk, i) in annotated" :key="i">
        <mark v-if="chunk.mark" class="bg-yellow-200">{{ chunk.text }}</mark>
        <span v-else>{{ chunk.text }}</span>
      </template>
    </p>
  </div>
</template>
