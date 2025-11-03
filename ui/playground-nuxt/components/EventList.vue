<script setup lang="ts">
import type { EventOut } from "~/types/events"

const props = defineProps<{ events: EventOut[], filters: { types: string[], minConfidence: number, query: string } }>()
const emit = defineEmits(['select'])

const filtered = computed(() => {
  return (props.events || []).filter(e => {
    const type = e.type || ''
    const conf = e.confidence ?? (e.attributes?.confidence ?? 0)
    const txt = JSON.stringify(e).toLowerCase()
    const passType = props.filters.types.length === 0 || props.filters.types.includes(type)
    const passConf = conf >= props.filters.minConfidence
    const passQuery = !props.filters.query || txt.includes(props.filters.query.toLowerCase())
    return passType && passConf && passQuery
  })
})

const groups = computed(() => {
  const by: Record<string, EventOut[]> = {}
  for (const e of filtered.value) {
    const t = e.type || 'unknown'
    by[t] ||= []
    by[t].push(e)
  }
  return by
})

function labLabel(e: EventOut) {
  const a = e.attributes || {}
  const parts: string[] = []
  if (a.analyte) parts.push(String(a.analyte))
  if (a.value !== undefined || a.unit) {
    const v = a.value !== undefined ? String(a.value) : ''
    const u = a.unit || ''
    parts.push([v, u].filter(Boolean).join(' '))
  }
  if (a.loinc) parts.push(`LOINC ${a.loinc}`)
  return parts.filter(Boolean).join(' — ')
}
</script>

<template>
  <div class="bg-white border rounded p-3 space-y-4">
    <div v-if="!filtered.length" class="text-sm text-gray-500">No events.</div>
    <div v-for="(items, type) in groups" :key="type" class="space-y-2">
      <div class="flex items-center gap-2">
        <EventTypePill :type="type" />
        <span class="text-xs text-gray-500">({{ items.length }})</span>
      </div>
      <ul class="space-y-1">
        <li v-for="e in items" :key="e.event_id || e.id"
            class="border rounded px-2 py-1 text-sm hover:bg-gray-50 cursor-pointer"
            @click="emit('select', e)">
          <div class="flex items-center justify-between">
            <div class="truncate flex items-center gap-2">
              <EventTypePill :type="e.type" />
              <span v-if="e.type==='laboratory'">{{ labLabel(e) }}</span>
              <span v-else>{{ e.attributes?.drug || e.attributes?.proc_name || e.attributes?.analyte || e.attributes?.dx_name || e.type }}</span>
            </div>
            <div class="text-xs text-gray-500">{{ (e.confidence ?? e.attributes?.confidence ?? 0).toFixed(2) }}</div>
          </div>
          <div class="text-xs text-gray-500 truncate" v-if="e.type!=='laboratory'">
            <template v-if="e.type==='medication' && e.attributes">
              {{ e.attributes.dose_value }} {{ e.attributes.dose_unit }} • {{ e.attributes.route }} • {{ e.attributes.frequency_normalized }}
            </template>
            <template v-else-if="e.type==='laboratory' && e.attributes">
              <!-- handled above -->
            </template>
            <template v-else>
              {{ e.attributes && Object.keys(e.attributes).join(', ') }}
            </template>
          </div>
        </li>
      </ul>
    </div>
  </div>
</template>
