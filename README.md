# EvideM — Motor de Extracción de Evidencia Clínica (ES)

Estado: Alpha v0.1.0 · Licencia: MIT · Python ≥ 3.9 · Plataforma: On‑prem/CPU (GPU opcional)

A continuación se presenta un README ejecutivo‑técnico, orientado a equipos técnicos y gerenciales. Equilibra ambición con transparencia del estado actual, e incluye instrucciones reales de instalación/uso y enlaces del repositorio.


## Resumen ejecutivo

- Qué es: EvideM es un motor modular para extraer evidencia clínica estructurada a partir de textos médicos en español (nativas, escaneadas con OCR y manuscritas OCRizadas), con foco en auditoría en salud y gestión de riesgo (contexto Colombia).
- Valor: Convierte historias clínicas en datos confiables y trazables (medicamentos, diagnósticos, laboratorios, procedimientos, relaciones temporales) enlazados a terminologías estándar (ATC, ICD‑10, LOINC, SNOMED) para acelerar auditorías, reducir glosas y fortalecer calidad asistencial.
- Madurez (Fase 1 ~97%): extracción híbrida (reglas + modelos), normalización semántica unificada, validadores clínicos iniciales, manejo temporal MVP+, pipeline end‑to‑end y ejecución batch. Pendientes clave: conversiones de unidades específicas por analito, ampliar cobertura dx/proc, afinamiento de validadores y TLINKs.


## Tabla de contenidos

- Instalación rápida
- Uso básico (código y CLI)
- Capacidades clave y estado actual
- Roadmap (6–9 meses)
- Arquitectura y fundamentos
- Modelos utilizados
- Rendimiento y escalabilidad
- Calidad, pruebas y cobertura
- Configuración por institución (JSON)
- Integración y operación (Batch, Librería, API on‑prem)
- KPIs de éxito
- Gobierno, seguridad y privacidad
- Riesgos y mitigaciones
- Benchmarks
- Contribuir y enlaces
- Licencia


## Instalación rápida

```bash
# Clonar el repositorio
git clone https://github.com/evidem/clinical-extractor.git
cd clinical-extractor

# Crear entorno virtual
python -m venv venv
source venv/bin/activate  # En Windows: venv\Scripts\activate

# Instalar dependencias
pip install -r requirements.txt

# Instalar el paquete en modo desarrollo
pip install -e .
```

Notas:
- Requiere Python 3.9+.
- Los modelos HF se descargan bajo demanda y pueden cachearse en `models/cache/`.


## Uso básico (código)

```python
from datetime import date
from src.extractors.preprocessor import ClinicalPreprocessor
from src.extractors.hybrid_extractor import HybridExtractor

# Inicializar componentes
pre = ClinicalPreprocessor()
hybrid = HybridExtractor()

# Texto clínico de ejemplo
text = "Paciente con Metformina 850 mg VO cada 12 horas. Omeprazol 20 mg oral por 14 días."
pre_out = pre.process(text)

# Usar el texto limpio (o secciones si se desea)
cleaned = pre_out["cleaned_text"]

# Extraer eventos clínicos (medicamentos vía motor híbrido)
med_candidates = hybrid.extract_medications(cleaned)

for c in med_candidates:
    print("Tipo:", c.kind)
    print("Fármaco:", c.attributes.get("drug"))
    print("Dosis:", c.attributes.get("dose_value"), c.attributes.get("dose_unit"))
    print("Vía:", c.attributes.get("route"))
    print("Frecuencia:", c.attributes.get("frequency_normalized"))
    print("Confianza:", c.confidence)
    print()
```


## CLI (Batch de notas)

Proceso de carpeta con notas .txt, fin a fin (medicamentos + labs), con catálogos opcionales:

```bash
# Forzar CPU para corridas locales
export MODEL_DEVICE=cpu

# Ejecutar extracción batch (genera un JSON por nota)
python scripts/extract_folder.py \
  --input ./samples/notes_sprintA \
  --output ./out \
  --atc ./catalogs/atc.json \
  --loinc ./catalogs/loinc.json
```

Notas:
- ATC/LOINC son opcionales; inclúyalos para habilitar normalización.
- Exclusiones a nivel de oración están activadas por defecto (EXCLUSION_SETTINGS).

Ejemplo de demo fin a fin en CPU:

```bash
export MODEL_DEVICE=cpu
PYTHONPATH=$(pwd) python scripts/demo_pipeline.py
```

Y para un resumen con muestras del repo:

```bash
PYTHONPATH=$(pwd) python scripts/extract_folder.py --input samples/notes_sprintA --output out --summary --demo
```


## Capacidades clave (qué resuelve hoy)

- Extracción clínica estructurada en español: medicamentos (dosis, vía, frecuencia), laboratorios (con unidades unificadas), diagnósticos y procedimientos (base).
- Normalización semántica: ATC (fármacos), LOINC (labs), ICD‑10/SNOMED (dx/proc) con trazabilidad y versionado de catálogos.
- Trazabilidad y explicabilidad: cada evento mantiene evidencia textual (spans) para auditoría.
- Temporalidad y relaciones: identificación de expresiones temporales y relaciones básicas (antes/después/solapamiento) via reglas configurables.
- Validación clínica: reglas para filtrar falsos positivos obvios, ordenar cronológicamente y asegurar coherencia básica.
- Salida lista para analítica: JSON homogéneo, listo para tableros, indicadores y comparativas.


## Estado actual (transparente)

Incluido hoy:
- Extracción híbrida de medicamentos y laboratorios con normalización a ATC/LOINC y unificación de unidades (p. ej., mg).
- Diagnósticos y procedimientos en versión base (patrones + semillas ICD‑10/SNOMED + ganchos de normalización).
- Inteligencia temporal MVP+ (detección de expresiones, anclajes, ventanas, frecuencias/duraciones) y relaciones temporales básicas (TLINKs).
- Validadores clínicos MVP+ (negación activa, ordenamiento de eventos de laboratorio, cordura de dosis) y ruta única de normalización.
- Pipeline end‑to‑end y modo batch (carpetas de notas), con catálogos opcionales y salida JSON con evidencia/intervalos.
- Versionado/metadata de catálogos incorporado en la salida para auditoría.
- Pruebas unitarias e integrales con datos de demostración, sin “mocks” en los flujos principales.

Pendiente (alto impacto priorizado):
- Conversiones de unidades específicas por analito (p. ej., mg/dL ↔ mmol/L dependientes del analito).
- Ampliar cobertura y profundidad de normalización para diagnósticos/procedimientos (ICD‑10/SNOMED).
- Validadores: rangos de dosis por fármaco y reglas específicas por sexo/enfermedad; deduplicación/interacciones.
- Pulido de granularidad temporal por atributo y calibración fina de TLINKs.
- Endurecimiento de QA y métricas de calidad para catálogos (colisiones de alias, completitud).

Notas de desempeño de modelos:
- Muy sólido en atributos de medicación y detección de negación/especulación en bench sintético.
- Expresiones temporales: cobertura razonable en MVP, con espacio de mejora.
- NER de enfermedad genérico en español: resultados discretos; se recomienda estrategia híbrida (patrones + semántica) para producción.


## Roadmap propuesto (6–9 meses)

Trimestre 1:
- Conversiones de unidades específicas por analito (labs).
- Ampliación de diagnósticos/procedimientos y normalización profunda.
- Validadores clínicos: rangos de dosis, reglas por sexo/enfermedad, deduplicación/interacciones.
- Calibración de TLINKs y granularidad temporal por atributo.

Trimestre 2:
- Servicio API on‑prem listo para producción con observabilidad (logs/métricas) y tolerancia a fallas.
- Integraciones con ETL/ESB institucional y tableros de auditoría.
- Mapeo opcional a perfiles FHIR para interoperabilidad.

Trimestre 3:
- Optimización de rendimiento (GPU/INT8 opcional, warm‑up, cachés).
- Ampliación de casos de uso (crónicos, farmacovigilancia, alertas de calidad).
- Programa de mejora continua con métricas externas (auditorías de aceptación).


## Arquitectura (alto nivel)

La arquitectura es modular y desacoplada:
1) Preprocesamiento (limpieza y detección de secciones)
2) Extracción híbrida (regex + NLP)
3) Normalización semántica (ATC/ICD‑10/LOINC/SNOMED)
4) Temporal (expresiones, anclajes y TLINKs básicos)
5) Validación clínica (reglas configurables)
6) Orquestación y formateo de salida

Estructura del proyecto:

```
EvideM/
├── src/
│   ├── core/           # Entidades de dominio y contratos
│   ├── extractors/     # Motores de extracción (regex, NLP, híbrido)
│   ├── normalizers/    # Normalización semántica
│   ├── temporal/       # Procesamiento temporal
│   ├── validators/     # Validación clínica
│   └── orchestrator/   # Orquestación de pipeline
├── models/             # Caché de modelos
├── configs/            # Configuración
├── tests/              # Pruebas unitarias e integrales
├── notebooks/          # Notebooks de desarrollo
└── examples/           # Ejemplos de uso
```


## Modelos utilizados

- General Clinical NER: PlanTL‑GOB‑ES/bsc‑bio‑ehr‑es‑pharmaconer
- Atributos de medicación: medspaner/roberta‑es‑clinical‑trials‑medic‑attr‑ner
- Expresiones temporales: medspaner/roberta‑es‑clinical‑trials‑temporal‑ner
- Entidades UMLS: medspaner/roberta‑es‑clinical‑trials‑umls‑7sgs‑ner

Sugerencia: balancear precisión y latencia; usar reglas donde aportan precisión determinística y modelos donde aportan cobertura.


## Rendimiento y escalabilidad

- Eficiencia en CPU: inferencia por ventanas para notas largas; carga perezosa de modelos.
- Escalado horizontal: particionar por documentos; contenedorización para distribuir carga.
- Optimizaciones futuras: caché/warm‑up en alta concurrencia; GPU/INT8 opcionales según TCO.


## Calidad, pruebas y cobertura

Estrategia de calidad:
- Sin “mocks” en rutas principales (sí datos de demo); trazabilidad completa; ruta única de normalización.
- Estilo/formatos/tipos consistentes; cobertura de pruebas útil.

Comandos:

```bash
# Ejecutar todo
pytest

# Con cobertura
pytest --cov=evidem --cov-report=html

# Archivo específico
pytest tests/test_medications.py

# Formato y estática
black src tests
mypy src
pylint src
```


## Configuración por institución (JSON)

La carpeta `src/config/` admite personalización opcional, con defaults integrados:
- `sections.json`: mapeo de secciones a aliases.
- `disease_periods.json`: ventanas temporales por enfermedad.
- `diseases.json`: códigos canónicos y sinónimos para packs y detección.
- `lab_unit_conversions.json`: conversiones específicas por analito.
- `lab_canonical_units.json`: normalización de casing de unidades.


## Integración y operación

Modos soportados:
- Lote (Batch): procesamiento de carpetas de notas .txt para humo/pilotos/corridas regulares.
- Librería embebible: integración directa en pipelines ETL/analítica.
- Servicio API on‑prem (ruta natural): empaquetable en microservicio, sin exfiltración.

On‑prem por diseño: apto para entornos sin salida a Internet; CPU por defecto; GPU opcional.

Uso de contratos (DTOs) con el pipeline:

```python
from src.core.contracts import ExtractionRequest as ContractsRequest
from src.pipeline.extraction_pipeline import ExtractionPipeline, ExtractionRequest

c_req = ContractsRequest(
    patient_id="P1",
    document_id="D1",
    document_date="2025-11-03",
    document_type="nota_evolucion",
    text="Paciente con HTA y DM2..."
)
pipe = ExtractionPipeline()
# El adaptador acepta dicts u objetos Pydantic
req = ExtractionRequest.from_contracts(c_req.model_dump())
resp = pipe.run(req)
print(resp.model_dump())
```


## KPIs de éxito (seguimiento recomendado)

- Precisión/recuperación por entidad (meds, labs, dx, proc) con metas por dominio.
- Tasa de falsos positivos post‑validador.
- Tiempo medio por documento y throughput horario en CPU.
- Reducción de horas de auditoría manual y de glosas.
- Cobertura de catálogos (porcentaje de eventos normalizados).
- Trazabilidad: % de eventos con evidencia y metadatos completos.


## Gobierno, seguridad y privacidad

- On‑premise y sin exfiltración: PHI no sale del perímetro institucional.
- Determinismo donde importa: reglas/validadores dan reproducibilidad; modelos dan cobertura.
- Auditoría nativa: evidencia textual y metadatos de versión en la salida.


## Riesgos y mitigaciones

- Calidad OCR/ruido: preprocesamiento robusto y reglas tolerantes; incorporar feedback de campo.
- Cobertura dx/proc: expansión con listas clínicas validadas y semillas ICD‑10/SNOMED; pruebas dirigidas por casos prioritarios.
- Conversiones de laboratorio: tablas específicas por analito; validación con referentes de laboratorio.
- Deriva de modelos: versiones congeladas, monitoreo de calidad y actualización controlada; fallback por reglas.
- Sostenibilidad de catálogos: QA y versionado con métricas de integridad y colisiones.


## Benchmarks

Suite de benchmarking con datos sintéticos para evaluar modelos españoles por rol.

```bash
python benchmarks/run_benchmarks.py
```

Genera un resumen en consola y `benchmarks/report.json`. Opcionalmente, para incluir líneas base de spaCy:

```bash
python -m spacy download es_core_news_lg
python -m spacy download es_dep_news_trf
```


## Contribuir y enlaces

- Estado del proyecto: Alpha (0.1.0)
- Ramas: `main` (estables); PRs bienvenidas
- Issues: https://github.com/evidem/clinical-extractor/issues
- Documentación: https://evidem.readthedocs.io

Buenas prácticas de contribución:
- Mantener una única ruta de normalización.
- Estilo consistente (Black/Isort), tipos (mypy), lint (pylint).
- Pruebas unitarias e integrales para cambios relevantes; evitar mocks en rutas principales.


## Licencia

Este proyecto está licenciado bajo MIT. Ver `LICENSE`.
