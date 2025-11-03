<script setup lang="ts">
import type { EventOut } from "~/types/events"
const props = defineProps<{ event: EventOut | null }>()

const codeLinks = computed(() => {
  const e = props.event
  if (!e) return [] as { label: string, code: string, url: string }[]
  const a = e.attributes || {}
  const links: { label: string, code: string, url: string }[] = []
  if (a.atc) links.push({ label: 'ATC', code: a.atc, url: `https://www.whocc.no/atc_ddd_index/?code=${encodeURIComponent(a.atc)}` })
  if (a.loinc) links.push({ label: 'LOINC', code: String(a.loinc), url: `https://loinc.org/${encodeURIComponent(String(a.loinc))}/` })
  if (a.icd10) links.push({ label: 'ICD-10', code: a.icd10, url: `https://icd.who.int/browse10/2019/en#/${encodeURIComponent(a.icd10)}` })
  if (a.snomed) links.push({ label: 'SNOMED', code: String(a.snomed), url: `https://browser.ihtsdotools.org/?perspective=full&conceptId1=${encodeURIComponent(String(a.snomed))}` })
  return links
})
</script>

<template>
  <div v-if="event" class="bg-white border rounded p-3">
    <div class="flex items-center justify-between">
      <div class="font-medium">Details</div>
    </div>
    <div class="mt-2 text-sm">
      <div class="mb-2"><span class="text-gray-500">Type:</span> <EventTypePill :type="event.type" /></div>
      <div class="mb-2"><span class="text-gray-500">ID:</span> {{ event.event_id || event.id }}</div>
      <div class="mb-2"><span class="text-gray-500">Confidence:</span> {{ (event.confidence ?? event.attributes?.confidence ?? 0).toFixed(2) }}</div>
      <div class="mb-2"><span class="text-gray-500">Attributes:</span></div>
      <pre class="text-xs bg-gray-50 border rounded p-2">{{ JSON.stringify(event.attributes, null, 2) }}</pre>
      <div v-if="codeLinks.length" class="mt-3 space-y-1">
        <div class="text-sm font-medium">Codes</div>
        <ul class="text-sm list-disc list-inside">
          <li v-for="c in codeLinks" :key="c.label">
            <span class="font-medium">{{ c.label }}:</span>
            <a :href="c.url" class="text-blue-700 underline" target="_blank" rel="noopener">{{ c.code }}</a>
          </li>
        </ul>
      </div>
    </div>
  </div>
</template>
