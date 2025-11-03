<script setup lang="ts">
const props = defineProps<{ version: any }>()
</script>

<template>
  <div class="bg-white border rounded p-3 space-y-2">
    <div class="text-sm font-medium">Meta / Versions</div>
    <div class="text-xs text-gray-600">Device: {{ props.version?.model_device || props.version?.device || 'n/a' }}</div>
    <div class="text-xs text-gray-600">Models: <span class="break-all">{{ (props.version?.models || []).join(', ') }}</span></div>
    <div class="text-xs text-gray-600">Catalogs: ATC {{ props.version?.catalogs?.atc_version || 'n/a' }}, LOINC {{ props.version?.catalogs?.loinc_version || 'n/a' }}</div>
    <div class="text-xs text-gray-600">Strategy: {{ JSON.stringify(props.version?.strategy || {}) }}</div>
    <details class="text-xs">
      <summary class="cursor-pointer">Config paths</summary>
      <pre class="bg-gray-50 border rounded p-2 text-[11px] whitespace-pre-wrap">{{ JSON.stringify(props.version?.config_paths || {}, null, 2) }}</pre>
    </details>
  </div>
</template>
