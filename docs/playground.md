# EvideM Playground

This document explains how to run the EvideM API and the Nuxt-based Playground UI to test the extraction engine interactively.

## Prerequisites
- Python 3.9+
- Node.js 18+

## Run the API (FastAPI)

```bash
cd /Users/orlandoandresfajardo/EvideM
python -m venv .venv && source .venv/bin/activate
pip install -e .
export MODEL_DEVICE=cpu  # or cuda if available
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload --timeout-keep-alive 120
```

API endpoints:
- POST /api/extract – single-response extraction
- GET /api/health – readiness and model device
- GET /api/version – catalogs, models, config paths
- WS  /ws/extract – progressive mode; send JSON payload and receive staged updates

## Run the Playground (Nuxt 3)

Create a new Nuxt app alongside the repo (or inside a `ui/` folder):

```bash
# Example structure
mkdir -p ../evidem-playground && cd ../evidem-playground
npx nuxi init . --force
npm i -D tailwindcss postcss autoprefixer
npx tailwindcss init -p
npm i
npm run dev
```

Configure the API base (e.g., http://localhost:8000). Add a simple composable to call the API and a WS client for progressive mode.

## Modes
- Single response: POST payload; UI shows full results when done.
- Progressive: Open WebSocket to /ws/extract; send the same payload; UI updates per-stage and shows final results.

## Controls
- temporal (on/off)
- validator (on/off)
- tlinks (on/off)
- auto_diseases (on/off)
- diseases (multi-select)
- max_disease_packs (1..3)
- Advanced: strategy preset (balanced/regex_first/nlp_first), section_gating
- UI filters: event types, confidence threshold, search

## Metadata surfaced
- model_device
- models loaded (HF repo ids)
- catalogs versions (ATC/LOINC)
- config paths used (sections, diseases, periods, conversions)
- packs selected and selection mode
- per-stage timing when available
- thresholds and exclusions summary

## Samples
Run with bundled samples:

```bash
PYTHONPATH=$(pwd) python scripts/extract_folder.py \
  --input samples/notes_sprintA \
  --output out --summary --demo
```

Copy one of the notes into the Playground textarea to test.
