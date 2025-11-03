# EvideM - Clinical Evidence Extraction Engine

A robust, modular, and scalable engine for extracting structured clinical evidence from Spanish medical texts, designed for healthcare audit and risk management in Colombia.

## Overview

EvideM transforms clinical histories (native, scanned, and handwritten OCR-processed) into structured and explainable evidence including:
- Medications (with ATC codes)
- Diagnoses (ICD-10, SNOMED CT)
- Laboratory results (LOINC)
- Procedures
- Temporal relationships
- Clinical encounters

## Key Features

- **Hybrid Extraction**: Combines rule-based (regex) precision with NLP model coverage
- **Spanish Clinical NLP**: Integrates pre-trained Spanish biomedical models
- **Temporal Intelligence (planned)**: Temporal expressions via HF model; full date normalization pending
- **Clinical Validation**: Disease and gender-specific validation rules
- **Full Traceability**: Every extraction includes source evidence with spans
- **Modular Architecture**: Easy to extend and maintain

## Quick Start

### Installation

```bash
# Clone the repository
git clone https://github.com/evidem/clinical-extractor.git
cd clinical-extractor

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install in development mode
pip install -e .
```

### Basic Usage

```python
from datetime import date
from src.extractors.preprocessor import ClinicalPreprocessor
from src.extractors.hybrid_extractor import HybridExtractor

# Initialize components
pre = ClinicalPreprocessor()
hybrid = HybridExtractor()

# Process a clinical document (demo text)
text = "Paciente con Metformina 850 mg VO cada 12 horas. Omeprazol 20 mg oral por 14 días."
pre_out = pre.process(text)

# Optionally use detected sections; here we use full cleaned text
cleaned = pre_out["cleaned_text"]

# Extract clinical events (medications via hybrid)
med_candidates = hybrid.extract_medications(cleaned)

for c in med_candidates:
    print("Kind:", c.kind)
    print("Drug:", c.attributes.get("drug"))
    print("Dose:", c.attributes.get("dose_value"), c.attributes.get("dose_unit"))
    print("Route:", c.attributes.get("route"))
    print("Frequency:", c.attributes.get("frequency_normalized"))
    print("Confidence:", c.confidence)
    print()
```

## CLI (Batch extraction)

Process a folder of .txt notes end-to-end (medications + labs), with optional ATC/LOINC catalogs:

```bash
# Ensure CPU for local runs
export MODEL_DEVICE=cpu

# Run batch extraction (outputs one JSON per input note)
python scripts/extract_folder.py \
  --input ./notes \
  --output ./out \
  --atc ./catalogs/atc.json \
  --loinc ./catalogs/loinc.json
```

Notes:
- ATC/LOINC catalogs are optional; include them to enable normalization.
- Sentence-level exclusions are enabled by default via EXCLUSION_SETTINGS.

## Examples

A minimal example demonstrating preprocessing + hybrid extraction (meds + labs) with normalization, units, temporal attachment, and validator pass is available at:

- `scripts/demo_pipeline.py`

Run the example on CPU:

```bash
export MODEL_DEVICE=cpu
PYTHONPATH=. python scripts/demo_pipeline.py
```

## Demo

A small CPU-only demo pipeline is provided:

```bash
PYTHONPATH=$(pwd) python scripts/demo_pipeline.py
```

This will print a concise summary of extracted events (medications, laboratories, conditions, procedures) and the version metadata including catalog information.

For batch processing, use the CLI:

```bash
PYTHONPATH=$(pwd) python scripts/extract_folder.py --input samples/notes_sprintA --output out --summary --demo
```

## Architecture

The system follows a modular pipeline architecture:

1. **Preprocessing**: Text cleaning and clinical section detection
2. **Hybrid Extraction**: Regex patterns + NLP models
3. **Semantic Normalization**: Medical code mapping (ATC, ICD-10, LOINC)
4. **Temporal Structuring**: Date parsing and temporal relations (planned)
5. **Clinical Validation**: Consistency and constraint checking (planned)
6. **Output Formatting**: Structured results with full evidence

## Project Structure

```
EvideM/
├── src/
│   ├── core/           # Domain entities and contracts
│   ├── extractors/     # Extraction engines (regex, NLP, hybrid)
│   ├── normalizers/    # Semantic normalization
│   ├── temporal/       # Temporal processing (planned)
│   ├── validators/     # Clinical validation (planned)
│   └── orchestrator/   # Pipeline orchestration (planned)
├── models/             # Pre-trained model cache
├── configs/            # Configuration files
├── tests/              # Test suite
├── notebooks/          # Jupyter notebooks for development
└── examples/           # Usage examples
```

## Models Used

- **General Clinical NER**: PlanTL-GOB-ES/bsc-bio-ehr-es-pharmaconer
- **Medication Attributes**: medspaner/roberta-es-clinical-trials-medic-attr-ner
- **Temporal Expressions**: medspaner/roberta-es-clinical-trials-temporal-ner
- **UMLS Entities**: medspaner/roberta-es-clinical-trials-umls-7sgs-ner

## Development

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=evidem --cov-report=html

# Run specific test file
pytest tests/test_medications.py
```

### Code Quality

```bash
# Format code
black src tests

# Type checking
mypy src

# Linting
pylint src
```

## Benchmarks

A self-contained benchmarking script is available to evaluate Spanish clinical NLP models by role with robust synthetic data.

Run:

```bash
python benchmarks/run_benchmarks.py
```

It will print a console summary and save a JSON report at `benchmarks/report.json`.

Optional: to include spaCy speed baselines, install spaCy models:

```bash
python -m spacy download es_core_news_lg
python -m spacy download es_dep_news_trf
```

## Contributing

Please read [CONTRIBUTING.md](CONTRIBUTING.md) for details on our code of conduct and the process for submitting pull requests.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- Spanish clinical NLP models from PlanTL-GOB-ES and medspaner
- Medical terminologies: ATC, ICD-10, LOINC, SNOMED CT
- Colombian healthcare context and requirements

## Configurability (JSON)

The engine supports institution-level customization via JSON files in `src/config/`.
All configs are optional; built-in defaults are used when a file is absent.

- `sections.json`: map of section identifiers to header aliases.
  - Schema: `{ "medicacion": ["medicación", "tratamiento", ...], ... }`
- `disease_periods.json`: disease-specific temporal windows.
  - Schema: `{ "ERC": {"start_offset_months": -6, "end_offset_months": 6, "reference_month": 6, "reference_day": 30 }, ... }`
- `diseases.json`: canonical disease codes and synonyms for pack selection and detection.
  - Schema: `{ "canonical": ["VIH", "ERC", ...], "synonyms": { "CKD": "ERC", "HIV": "VIH", ... } }`
- `lab_unit_conversions.json`: analyte-specific conversions.
  - Schema: `{ "glucosa": { "pairs": [["mmol/L", "mg/dL", 18.0], ["mg/dL", "mmol/L", 0.0555]] }, ... }`
- `lab_canonical_units.json`: unit casing normalization.
  - Schema: `{ "mg/dl": "mg/dL", "mmol/l": "mmol/L", ... }`

## Using contracts DTOs with the pipeline

If you prefer the canonical API models in `src/core/contracts.py`, you can construct a contracts `ExtractionRequest`
and adapt it to the pipeline entrypoint using the built-in adapter. This is the recommended entry path for new integrations.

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
# Use the adapter; it accepts dicts or Pydantic objects
req = ExtractionRequest.from_contracts(c_req.model_dump())
resp = pipe.run(req)
print(resp.model_dump())
```

Notes:
- The internal `pipeline.ExtractionRequest` exists for backward compatibility and internal use. For new code, prefer `core/contracts` + `ExtractionRequest.from_contracts(...)`.
- This paves the way to deprecate the internal DTO once legacy uses are removed.
