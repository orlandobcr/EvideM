<script setup lang="ts">
const props = defineProps<{ type: string }>()
const color = computed(() => {
  switch ((props.type || '').toLowerCase()) {
    case 'medication': return 'bg-blue-100 text-blue-800 border-blue-200'
    case 'laboratory': return 'bg-green-100 text-green-800 border-green-200'
    case 'condition': return 'bg-purple-100 text-purple-800 border-purple-200'
    case 'procedure': return 'bg-amber-100 text-amber-800 border-amber-200'
    default: return 'bg-gray-100 text-gray-800 border-gray-200'
  }
})
</script>

<template>
  <span class="inline-flex items-center px-2 py-0.5 text-xs rounded-full border" :class="color">{{ type }}</span>
</template>
