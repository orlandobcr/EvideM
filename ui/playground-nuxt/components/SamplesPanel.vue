<script setup lang="ts">
const cfg = useRuntimeConfig()
const apiBase = cfg.public.apiBase as string

const groups = ref<Record<string, {name:string, path:string}[]>>({})
const loading = ref(false)
const error = ref<string| null>(null)

const emit = defineEmits(['load', 'packs'])

async function fetchSamples() {
  loading.value = true
  error.value = null
  try {
    const res = await $fetch<{groups: Record<string, {name:string, path:string}[]>}>(`${apiBase}/api/samples`)
    groups.value = res.groups || {}
  } catch (e:any) { error.value = e.message || 'Failed to load samples' }
  finally { loading.value = false }
}

async function loadSample(g: string, name: string) {
  loading.value = true
  try {
    const res = await $fetch<{text:string}>(`${apiBase}/api/sample`, { query: { group: g, name } })
    emit('load', res.text)
  } catch (e:any) { error.value = e.message || 'Failed to fetch sample' }
  finally { loading.value = false }
}

// Generator controls
const docType = ref<'history'|'epicrisis'|'hospitalization'>('history')
const lengthFactor = ref(3)

async function generateNote(diseases?: string[]) {
  loading.value = true
  error.value = null
  try {
    const body: any = { meds: 2, labs: 2, doc_type: docType.value, length: lengthFactor.value }
    if (diseases && diseases.length) body.diseases = diseases
    const res = await $fetch<{text:string}>(`${apiBase}/api/generate_note`, { method: 'POST', body })
    emit('load', res.text)
    if (diseases && diseases.length) emit('packs', diseases)
  } catch (e:any) { error.value = e.message || 'Failed to generate note' }
  finally { loading.value = false }
}

// Curated scenarios
const scenarios = ref([
  { label: 'HTA + DM2', diseases: ['HTA', 'DM2'] },
  { label: 'VIH', diseases: ['VIH'] },
  { label: 'ERC', diseases: ['ERC'] },
  { label: 'CANCER', diseases: ['CANCER'] },
  { label: 'EMBARAZO', diseases: ['EMBARAZO'] },
  { label: 'PEDIATRIA', diseases: ['PEDIATRIA'] },
])
const selectedScenario = ref(scenarios.value[0].label)

function currentScenarioDiseases(): string[] {
  const s = scenarios.value.find(s => s.label === selectedScenario.value)
  return s ? s.diseases : []
}

function generateScenario() {
  return generateNote(currentScenarioDiseases())
}

onMounted(fetchSamples)
</script>

<template>
  <div class="bg-white border rounded p-3 space-y-3">
    <div class="flex items-center justify-between">
      <div class="text-sm font-medium">Samples</div>
      <button class="text-xs underline" @click="fetchSamples">Refresh</button>
    </div>
    <div v-if="error" class="text-xs text-red-600">{{ error }}</div>
    <div v-if="loading" class="text-xs text-gray-500">Loading…</div>

    <!-- Curated scenarios -->
    <div class="flex flex-wrap items-center gap-2">
      <label class="text-xs text-gray-600">Scenario</label>
      <select v-model="selectedScenario" class="border rounded px-2 py-1 text-sm">
        <option v-for="s in scenarios" :key="s.label" :value="s.label">{{ s.label }}</option>
      </select>
      <button class="btn" @click="generateScenario">Insert</button>
    </div>

    <!-- Generator controls -->
    <div class="flex flex-wrap items-center gap-3">
      <div class="flex items-center gap-2">
        <label class="text-xs text-gray-600">Document</label>
        <select v-model="docType" class="border rounded px-2 py-1 text-sm">
          <option value="history">History</option>
          <option value="epicrisis">Epicrisis</option>
          <option value="hospitalization">Hospitalization</option>
        </select>
      </div>
      <div class="flex items-center gap-2">
        <label class="text-xs text-gray-600">Length</label>
        <input type="range" min="1" max="8" v-model.number="lengthFactor" />
        <span class="text-xs text-gray-600 w-5 text-center">{{ lengthFactor }}</span>
      </div>
      <button class="btn" @click="() => generateNote()">Generate demo note</button>
    </div>

    <div class="space-y-2 max-h-60 overflow-auto">
      <div v-for="(files, g) in groups" :key="g">
        <div class="text-xs font-medium text-gray-600">{{ g }}</div>
        <ul class="text-sm">
          <li v-for="f in files" :key="f.name" class="flex items-center justify-between">
            <span class="truncate">{{ f.name }}</span>
            <button class="text-xs text-blue-700 underline" @click="loadSample(g, f.name)">Load</button>
          </li>
        </ul>
      </div>
    </div>
  </div>
</template>

<style scoped>
.btn { @apply bg-gray-900 text-white px-3 py-1.5 rounded hover:bg-black disabled:opacity-50; }
</style>
