export type EventType = 'medication' | 'laboratory' | 'condition' | 'procedure' | string

export interface Evidence {
  text?: string
  section?: string
  span?: [number, number]
  context?: string
  extraction_method?: string
  source_document?: string | null
  page_number?: number | null
}

export interface EventAttributes {
  // Shared
  drug?: string
  analyte?: string
  proc_name?: string
  dx_name?: string
  confidence?: number
  // Meds
  dose_value?: number
  dose_unit?: string
  route?: string
  frequency_normalized?: string
  duration?: string
  // Labs
  value?: number | string
  unit?: string
  // Normalized codes
  atc?: string
  loinc?: string
  icd10?: string
  snomed?: string | number
  // Temporal (MVP)
  date?: string
  time?: string
  // Other arbitrary attributes
  [k: string]: any
}

export interface EventOut {
  event_id?: string
  id?: string
  type: EventType
  attributes: EventAttributes
  confidence?: number
  evidence?: Evidence
}
