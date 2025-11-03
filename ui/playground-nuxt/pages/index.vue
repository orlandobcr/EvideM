<script setup lang="ts">
const cfg = useRuntimeConfig()
const apiBase = cfg.public.apiBase as string

const text = ref("")
const patientId = ref("demo-p")
const docId = ref("demo-d")

const mode = ref<'single'|'progressive'>('single')
const options = reactive({
  temporal: true,
  validator: false,
  tlinks: true,
  auto_diseases: true,
  diseases: [] as string[],
  max_disease_packs: 2,
  strategy: 'balanced',
  section_gating: true
})

const loading = ref(false)
const error = ref<string| null>(null)
const result = ref<any>(null)
const status = ref<string>('idle')
const selectedEvent = ref<any | null>(null)

const filters = ref({ types: [] as string[], minConfidence: 0, query: '' })
const availableTypes = computed(() => {
  const events = result.value?.events || []
  const set = new Set<string>()
  for (const e of events) set.add(e.type || e.event_type || 'unknown')
  return Array.from(set)
})

async function runSingle() {
  loading.value = true
  error.value = null
  result.value = null
  selectedEvent.value = null
  try {
    const res = await $fetch(`${apiBase}/api/extract`, {
      method: 'POST',
      body: {
        patient_id: patientId.value,
        doc_id: docId.value,
        text: text.value,
        options: {
          temporal: options.temporal,
          validator: options.validator,
          tlinks: options.tlinks,
          auto_diseases: options.auto_diseases,
          diseases: options.diseases,
          max_disease_packs: options.max_disease_packs,
          strategy: options.strategy,
          section_gating: options.section_gating
        }
      }
    })
    result.value = res
  } catch (e: any) {
    error.value = e?.data?.detail || e?.message || 'Request failed'
  } finally {
    loading.value = false
  }
}

let socket: WebSocket | null = null
function cancelWS() {
  socket?.close()
  status.value = 'cancelled'
}
async function runWS() {
  loading.value = true
  error.value = null
  result.value = null
  selectedEvent.value = null
  status.value = 'connecting'
  try {
    socket = new WebSocket(apiBase.replace('http', 'ws') + '/ws/extract')
    socket.onopen = () => {
      status.value = 'running'
      socket?.send(JSON.stringify({
        patient_id: patientId.value,
        doc_id: docId.value,
        text: text.value,
        options: {
          auto_diseases: options.auto_diseases,
          diseases: options.diseases,
          max_disease_packs: options.max_disease_packs,
          strategy: options.strategy,
          section_gating: options.section_gating
        }
      }))
    }
    socket.onmessage = (ev) => {
      const msg = JSON.parse(ev.data)
      if (msg.type === 'status') {
        status.value = msg.stage
      } else if (msg.type === 'result') {
        result.value = msg.data
      }
    }
    socket.onerror = () => {
      error.value = 'WebSocket error'
    }
    socket.onclose = () => {
      loading.value = false
      if (!result.value && !error.value) status.value = 'closed'
    }
  } catch (e: any) {
    error.value = e?.message || 'WebSocket failed'
    loading.value = false
  }
}
</script>

<template>
  <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
    <section>
      <div class="space-y-4">
        <!-- New: OCR panel -->
        <OcrPanel @insert="(txt:string)=> text = txt" />
        <!-- Samples panel -->
        <SamplesPanel @load="(txt:string)=> text = txt" @packs="(ds:string[])=>{ options.diseases = ds; options.auto_diseases = false }" />
        <div class="flex items-center gap-3">
          <label class="text-sm text-gray-600 w-24">Patient</label>
          <input v-model="patientId" class="input" />
          <label class="text-sm text-gray-600 w-16">Doc</label>
          <input v-model="docId" class="input" />
        </div>
        <div class="flex items-center gap-3">
          <label class="text-sm text-gray-600 w-24">Mode</label>
          <select v-model="mode" class="input">
            <option value="single">Single response</option>
            <option value="progressive">Progressive (WS)</option>
          </select>
        </div>
        <textarea v-model="text" rows="14" class="input w-full" placeholder="Paste clinical note here"></textarea>
        <div class="flex items-center gap-2">
          <button class="btn" :disabled="loading" @click="mode==='single'? runSingle(): runWS()">
            {{ loading ? 'Running…' : 'Run' }}
          </button>
          <button v-if="mode==='progressive'" class="btn-outline" @click="cancelWS">Cancel</button>
        </div>
        <details class="bg-white border rounded p-3">
          <summary class="font-medium">Controls</summary>
          <div class="grid grid-cols-2 gap-3 mt-3">
            <label class="inline-flex items-center gap-2"><input type="checkbox" v-model="options.temporal"/> Temporal</label>
            <label class="inline-flex items-center gap-2"><input type="checkbox" v-model="options.validator"/> Validator</label>
            <label class="inline-flex items-center gap-2"><input type="checkbox" v-model="options.tlinks"/> TLINKs</label>
            <label class="inline-flex items-center gap-2"><input type="checkbox" v-model="options.auto_diseases"/> Auto diseases</label>
            <div>
              <div class="text-xs text-gray-600">Force packs (comma)</div>
              <input class="input" :value="options.diseases.join(',')" @input="options.diseases = ($event.target as HTMLInputElement).value.split(',').map(s=>s.trim()).filter(Boolean)" />
            </div>
            <div>
              <div class="text-xs text-gray-600">Max packs</div>
              <input type="number" min="1" max="3" class="input" v-model.number="options.max_disease_packs" />
            </div>
            <div>
              <div class="text-xs text-gray-600">Strategy</div>
              <select class="input" v-model="options.strategy">
                <option value="balanced">Balanced</option>
                <option value="regex_first">Regex first</option>
                <option value="nlp_first">NLP first</option>
              </select>
            </div>
            <label class="inline-flex items-center gap-2"><input type="checkbox" v-model="options.section_gating"/> Section gating</label>
          </div>
        </details>
      </div>
    </section>
    <section>
      <div class="space-y-4">
        <EventFilters :available-types="availableTypes" v-model="filters" />
        <div class="grid grid-cols-1 gap-4">
          <EventList :events="result?.events || []" :filters="filters" @select="(e:any)=>selectedEvent=e" />
          <EvidenceHighlighter :source="text" :event="selectedEvent" />
          <EventDetails :event="selectedEvent" />
          <MetaPanel :version="result?.version || {}" />
        </div>
        <div v-if="error" class="p-3 bg-red-50 text-red-700 border border-red-200 rounded">{{ error }}</div>
        <div v-if="mode==='progressive'" class="text-xs text-gray-600">Status: {{ status }}</div>
        <details v-if="result" class="bg-white border rounded p-3">
          <summary class="font-medium">Raw JSON</summary>
          <pre class="text-xs overflow-auto max-h-[40vh]">{{ JSON.stringify(result, null, 2) }}</pre>
        </details>
      </div>
    </section>
  </div>
</template>

<style scoped>
.input { @apply border rounded px-3 py-2 bg-white w-full; }
.btn { @apply bg-gray-900 text-white px-4 py-2 rounded hover:bg-black disabled:opacity-50; }
.btn-outline { @apply border px-3 py-2 rounded; }
</style>
