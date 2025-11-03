<script setup lang="ts">
const cfg = useRuntimeConfig()
const apiBase = cfg.public.apiBase as string

const busy = ref(false)
const error = ref<string|null>(null)
const resultText = ref("")
const lang = ref('spa+eng')
const health = ref<{ok:boolean, version?:string, has_spanish?:boolean, languages?:string[], notes?:string[]}|null>(null)

const emit = defineEmits(['insert'])

async function checkHealth() {
  try {
    const res = await $fetch(`${apiBase}/api/ocr_health`)
    health.value = res as any
  } catch (e:any) {
    health.value = { ok: false, notes: [e?.message || 'health failed'] } as any
  }
}

onMounted(checkHealth)

async function ocrFile(file: File) {
  busy.value = true
  error.value = null
  resultText.value = ""
  try {
    const fd = new FormData()
    fd.append('file', file)
    const q = new URLSearchParams()
    if (lang.value) q.set('lang', lang.value)
    const res = await fetch(`${apiBase}/api/ocr?${q}`, { method: 'POST', body: fd })
    if (!res.ok) throw new Error(`OCR failed: ${res.status}`)
    const data = await res.json()
    resultText.value = data.text || ''
  } catch (e:any) {
    error.value = e?.message || 'OCR error'
  } finally {
    busy.value = false
  }
}

function onInput(ev: Event) {
  const t = ev.target as HTMLInputElement
  const f = t.files?.[0]
  if (f) ocrFile(f)
}

const over = ref(false)
function onDrop(ev: DragEvent) {
  ev.preventDefault()
  over.value = false
  const f = ev.dataTransfer?.files?.[0]
  if (f) ocrFile(f)
}
function onDragOver(ev: DragEvent) { ev.preventDefault(); over.value = true }
function onDragLeave(ev: DragEvent) { ev.preventDefault(); over.value = false }
</script>

<template>
  <div class="bg-white border rounded p-3 space-y-3">
    <div class="flex items-center justify-between">
      <div class="text-sm font-medium">OCR</div>
      <div class="text-xs text-gray-600" v-if="health">{{ health.ok ? `tesseract ${health.version}` : 'OCR unavailable' }}<span v-if="health?.has_spanish"> • spa</span></div>
    </div>
    <div class="flex items-center gap-2">
      <label class="text-xs text-gray-600">Lang</label>
      <input class="border rounded px-2 py-1 text-sm w-28" v-model="lang" />
      <input type="file" accept="application/pdf,image/*" @change="onInput" />
    </div>
    <div class="border-2 border-dashed rounded p-4 text-sm text-gray-600 text-center"
         :class="over ? 'bg-gray-50' : ''"
         @drop="onDrop" @dragover="onDragOver" @dragleave="onDragLeave">
      Drag & drop PDF or image here
    </div>
    <div v-if="error" class="text-xs text-red-600">{{ error }}</div>
    <div v-if="busy" class="text-xs text-gray-600">Running OCR…</div>
    <div v-if="resultText" class="space-y-2">
      <div class="text-xs text-gray-600">OCR Result</div>
      <textarea class="w-full border rounded p-2 text-sm" rows="6" :value="resultText" readonly></textarea>
      <button class="btn" @click="$emit('insert', resultText)">Use extracted text</button>
    </div>
  </div>
</template>

<style scoped>
.btn { @apply bg-gray-900 text-white px-3 py-1.5 rounded hover:bg-black disabled:opacity-50; }
</style>
