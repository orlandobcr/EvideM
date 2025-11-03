<script setup lang="ts">
const props = defineProps<{
  availableTypes: string[]
  modelValue: { types: string[], minConfidence: number, query: string }
}>()
const emit = defineEmits(['update:modelValue'])

function toggleType(t: string) {
  const types = new Set(props.modelValue.types)
  if (types.has(t)) types.delete(t)
  else types.add(t)
  emit('update:modelValue', { ...props.modelValue, types: Array.from(types) })
}
</script>

<template>
  <div class="bg-white border rounded p-3 space-y-3">
    <div class="text-sm font-medium">Filters</div>
    <div class="flex flex-wrap gap-2">
      <button v-for="t in availableTypes" :key="t"
        class="px-2 py-1 rounded text-xs border"
        :class="modelValue.types.includes(t) ? 'bg-gray-900 text-white' : ''"
        @click="toggleType(t)">
        {{ t }}
      </button>
    </div>
    <div>
      <div class="text-xs text-gray-600">Min confidence: {{ modelValue.minConfidence.toFixed(2) }}</div>
      <input type="range" min="0" max="1" step="0.01"
             :value="modelValue.minConfidence"
             @input="emit('update:modelValue', { ...modelValue, minConfidence: parseFloat(($event.target as HTMLInputElement).value) })" />
    </div>
    <div>
      <div class="text-xs text-gray-600">Search</div>
      <input class="border rounded px-2 py-1 w-full" :value="modelValue.query" @input="emit('update:modelValue', { ...modelValue, query: ($event.target as HTMLInputElement).value })" />
    </div>
  </div>
</template>
