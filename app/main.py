# app/main.py
from __future__ import annotations

import os
import json
import asyncio
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Query, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import shutil

from src.pipeline.extraction_pipeline import ExtractionPipeline, ExtractionRequest

# OCR deps
try:
    import pytesseract  # type: ignore
    from pdf2image import convert_from_path  # type: ignore
    from pdf2image.exceptions import PDFInfoNotInstalledError  # type: ignore
    from PIL import Image  # type: ignore
except Exception:  # pragma: no cover - optional at runtime
    pytesseract = None  # type: ignore
    convert_from_path = None  # type: ignore
    PDFInfoNotInstalledError = Exception  # type: ignore
    Image = None  # type: ignore

MODEL_DEVICE = os.getenv("MODEL_DEVICE", "cpu")

app = FastAPI(title="EvideM API", version="0.1.0")

# CORS for Playground UI
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3002",
        "http://127.0.0.1:3002",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

_pipeline: Optional[ExtractionPipeline] = None
_models_loaded: List[str] = []


class ExtractOptions(BaseModel):
    temporal: bool = True
    validator: bool = False
    tlinks: bool = True
    diseases: Optional[List[str]] = None
    auto_diseases: bool = True
    max_disease_packs: int = 2
    strategy: Optional[str] = None  # balanced|regex_first|nlp_first
    section_gating: Optional[bool] = None


class ExtractIn(BaseModel):
    patient_id: str
    doc_id: str
    text: str
    dct: Optional[str] = None
    options: Optional[ExtractOptions] = None


@app.on_event("startup")
async def startup() -> None:
    global _pipeline, _models_loaded
    _pipeline = ExtractionPipeline()
    try:
        req = ExtractionRequest(patient_id="warmup", doc_id="warmup", text=".")
        _ = _pipeline.run(req)
    except Exception:
        pass
    try:
        from src.core.constants import MODEL_CONFIGS  # type: ignore

        _models_loaded = [cfg.get("model_name", "") for cfg in MODEL_CONFIGS.values() if isinstance(cfg, dict)]
    except Exception:
        _models_loaded = []


@app.get("/api/health")
def health() -> Dict[str, Any]:
    return {
        "ok": True,
        "warmed_up": _pipeline is not None,
        "device": MODEL_DEVICE,
        "models_loaded": _models_loaded,
    }


@app.get("/api/version")
def version() -> Dict[str, Any]:
    catalogs = {"atc_version": "seed-json", "loinc_version": "seed-json"}
    config_paths: Dict[str, str] = {}
    try:
        base = os.path.dirname(os.path.abspath(__file__))
        root = os.path.dirname(os.path.dirname(base))
        cfg_dir = os.path.join(root, "src", "config")
        for name in [
            "sections.json",
            "disease_periods.json",
            "diseases.json",
            "lab_unit_conversions.json",
            "lab_canonical_units.json",
        ]:
            p = os.path.join(cfg_dir, name)
            if os.path.exists(p):
                config_paths[name] = p
    except Exception:
        pass
    return {
        "catalogs": catalogs,
        "model_device": MODEL_DEVICE,
        "models": _models_loaded,
        "config_paths": config_paths,
    }


@app.get("/api/ocr_health")
def ocr_health() -> Dict[str, Any]:
    ok = pytesseract is not None
    version = None
    languages: List[str] = []
    has_spanish = False
    has_poppler = False
    notes: List[str] = []
    # poppler presence (for PDFs)
    try:
        has_poppler = bool(shutil.which("pdftoppm") or shutil.which("pdfinfo"))
    except Exception:  # pragma: no cover
        has_poppler = False
    if ok:
        try:
            version = pytesseract.get_tesseract_version().__str__()  # type: ignore[attr-defined]
        except Exception as e:  # pragma: no cover
            notes.append(f"tesseract version check failed: {e}")
        try:
            languages = pytesseract.get_languages(config="")  # type: ignore[attr-defined]
            has_spanish = any(l in ("spa", "spa_old") for l in languages)
        except Exception as e:  # pragma: no cover
            notes.append(f"language list failed: {e}")
    else:
        notes.append("pytesseract is not installed/imported")
    return {"ok": ok, "version": version, "languages": languages, "has_spanish": has_spanish, "has_poppler": has_poppler, "notes": notes}


@app.post("/api/ocr")
async def ocr_upload(file: UploadFile = File(...), lang: Optional[str] = None, dpi: int = 300) -> Dict[str, Any]:
    if pytesseract is None or Image is None:
        raise HTTPException(status_code=500, detail="OCR not available: missing pytesseract/Pillow")

    content_type = (file.content_type or "").lower()
    name = file.filename or "upload"
    text_out = []

    try:
        if content_type == "application/pdf" or name.lower().endswith(".pdf"):
            if convert_from_path is None:
                raise HTTPException(status_code=500, detail="PDF OCR not available: missing pdf2image/poppler (install poppler on macOS: brew install poppler)")
            import tempfile
            with tempfile.NamedTemporaryFile(suffix=".pdf", delete=True) as tmp:
                data = await file.read()
                tmp.write(data)
                tmp.flush()
                try:
                    # Try to auto-detect poppler_path
                    pp = shutil.which("pdftoppm")
                    ppi = shutil.which("pdfinfo")
                    poppler_dir = os.path.dirname(pp or ppi) if (pp or ppi) else None
                    if poppler_dir:
                        pages = convert_from_path(tmp.name, dpi=dpi, poppler_path=poppler_dir)
                    else:
                        pages = convert_from_path(tmp.name, dpi=dpi)
                except PDFInfoNotInstalledError:
                    raise HTTPException(status_code=500, detail="Poppler not found. Install with: brew install poppler")
                for img in pages:
                    t = pytesseract.image_to_string(img, lang=(lang or "spa+eng"))
                    text_out.append(t)
        else:
            # Image OCR path
            data = await file.read()
            import io
            img = Image.open(io.BytesIO(data))
            t = pytesseract.image_to_string(img, lang=(lang or "spa+eng"))
            text_out.append(t)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OCR failed: {e}")

    return {"filename": name, "text": "\n".join(text_out).strip()}


@app.post("/api/extract")
def extract(payload: ExtractIn) -> Dict[str, Any]:
    if _pipeline is None:
        raise HTTPException(status_code=503, detail="Pipeline not ready")

    req = ExtractionRequest(patient_id=payload.patient_id, doc_id=payload.doc_id, text=payload.text, dct=payload.dct)

    meta: Dict[str, Any] = {}
    if payload.options:
        opts = payload.options
        meta["auto_diseases"] = opts.auto_diseases
        meta["max_disease_packs"] = opts.max_disease_packs
        if opts.diseases:
            meta["diseases"] = opts.diseases
        if opts.strategy:
            meta["strategy"] = opts.strategy
        if opts.section_gating is not None:
            meta["section_gating"] = opts.section_gating
    req.sections = {"_meta": meta}

    resp = _pipeline.run(req)

    if payload.options and not payload.options.tlinks:
        resp.links = []
    out = resp.model_dump()

    out.setdefault("version", {})
    out["version"].setdefault("strategy", meta)
    out["version"].setdefault("model_device", MODEL_DEVICE)
    out["version"].setdefault("models", _models_loaded)

    return out


@app.websocket("/ws/extract")
async def ws_extract(ws: WebSocket):
    await ws.accept()
    if _pipeline is None:
        await ws.send_json({"type": "error", "message": "Pipeline not ready"})
        await ws.close()
        return
    task: Optional[asyncio.Task] = None

    async def run(payload: Dict[str, Any]):
        try:
            await ws.send_json({"type": "status", "stage": "start"})
            opts = payload.get("options", {})
            req = ExtractionRequest(
                patient_id=payload.get("patient_id", "ws"),
                doc_id=payload.get("doc_id", "ws"),
                text=payload.get("text", ""),
                dct=payload.get("dct"),
            )
            meta: Dict[str, Any] = {}
            for k in ("auto_diseases", "max_disease_packs", "diseases", "strategy", "section_gating"):
                if k in opts and opts[k] is not None:
                    meta[k] = opts[k]
            req.sections = {"_meta": meta}

            await ws.send_json({"type": "status", "stage": "preprocess"})
            resp = _pipeline.run(req)  # type: ignore[arg-type]

            await ws.send_json({"type": "status", "stage": "done"})
            data = resp.model_dump()
            data.setdefault("version", {})
            data["version"].setdefault("strategy", meta)
            data["version"].setdefault("model_device", MODEL_DEVICE)
            data["version"].setdefault("models", _models_loaded)
            await ws.send_json({"type": "result", "data": data})
            await ws.close()
        except Exception as e:
            await ws.send_json({"type": "error", "message": str(e)})
            await ws.close()

    try:
        while True:
            msg = await ws.receive_text()
            try:
                payload = json.loads(msg)
            except Exception:
                await ws.send_json({"type": "error", "message": "Invalid JSON"})
                continue
            if payload == {"type": "cancel"}:
                if task and not task.done():
                    task.cancel()
                    await ws.send_json({"type": "status", "stage": "cancelled"})
                await ws.close()
                break
            if task and not task.done():
                await ws.send_json({"type": "error", "message": "Task in progress"})
                continue
            task = asyncio.create_task(run(payload))
    except WebSocketDisconnect:
        if task and not task.done():
            task.cancel()
        return


# -----------------------------
# Samples and demo generation
# -----------------------------

SAMPLE_GROUPS = {
    "notes": os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "samples", "notes"),
    "notes_sprintA": os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "samples", "notes_sprintA"),
    "smoke_notes": os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "smoke_notes"),
}


@app.get("/api/samples")
def list_samples() -> Dict[str, Any]:
    out: Dict[str, Any] = {"groups": {}}
    for name, path in SAMPLE_GROUPS.items():
        files: List[Dict[str, str]] = []
        try:
            if os.path.isdir(path):
                for fn in sorted(f for f in os.listdir(path) if f.endswith(".txt")):
                    files.append({"name": fn, "path": f"{name}/{fn}"})
        except Exception:
            files = []
        out["groups"][name] = files
    return out


@app.get("/api/sample")
def get_sample(group: str = Query(...), name: str = Query(...)) -> Dict[str, Any]:
    base = SAMPLE_GROUPS.get(group)
    if not base:
        raise HTTPException(status_code=404, detail="Unknown group")
    fp = os.path.join(base, name)
    if not (os.path.isfile(fp) and fp.endswith(".txt")):
        raise HTTPException(status_code=404, detail="Sample not found")
    try:
        with open(fp, "r", encoding="utf-8") as f:
            txt = f.read()
        return {"group": group, "name": name, "text": txt}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class GenerateNoteIn(BaseModel):
    diseases: Optional[List[str]] = None
    meds: int = 2
    labs: int = 2
    doc_type: Optional[str] = "history"  # history | epicrisis | hospitalization
    length: Optional[int] = 3  # rough multiplier of sentences per section


@app.post("/api/generate_note")
def generate_note(payload: GenerateNoteIn) -> Dict[str, Any]:
    ds = [d.upper() for d in (payload.diseases or ["HTA", "DM2"])]
    L = max(1, int(payload.length or 3))

    # Default context (HTA/DM2/ERC/VIH)
    default_meds = [
        "Metformina 850 mg VO cada 12 horas",
        "Losartán 50 mg VO cada día",
        "Atorvastatina 20 mg noche",
        "Hidroclorotiazida 25 mg cada día",
    ]
    default_labs = [
        "Glucosa 106 mg/dL",
        "Creatinina 1.1 mg/dL",
        "Hemoglobina 14.5 g/dL",
        "HbA1c 7.2 %",
        "Perfil lipídico: LDL 118 mg/dL, HDL 39 mg/dL, TG 210 mg/dL",
    ]
    default_proc = [
        "Se realizó colecistectomía en marzo de 2023",
    ]

    # Scenario: CANCER (oncology meds, tumor markers)
    cancer_meds = [
        "Tamoxifeno 20 mg VO cada día",
        "Capecitabina 1250 mg/m2 VO cada 12 horas",
        "Paclitaxel 175 mg/m2 IV cada 21 días",
        "Ondansetrón 8 mg IV PRN náusea",
    ]
    cancer_labs = [
        "CA-125 38 U/mL",
        "CEA 7.2 ng/mL",
        "Hemograma: leucocitos 4.5 x10^3/µL, Hb 11.8 g/dL, plaquetas 190 x10^3/µL",
        "ALT 32 U/L, AST 28 U/L",
    ]
    cancer_proc = [
        "Quimioterapia ciclo 3 el 2025-08-12",
        "Mastectomía radical modificada derecha en 2022",
        "Colocación de reservorio subcutáneo en 2022",
    ]

    # Scenario: EMBARAZO (obstetric labs, supplements)
    embarazo_meds = [
        "Ácido fólico 1 mg VO cada día",
        "Sulfato ferroso 325 mg VO cada día",
        "Carbonato de calcio 600 mg VO cada día",
        "ASA 100 mg VO cada noche (prevención preeclampsia)",
    ]
    embarazo_labs = [
        "BHCG 12000 mUI/mL",
        "Hemoglobina 11.2 g/dL",
        "Urocultivo negativo",
        "Glucosa 1h post carga 132 mg/dL",
        "IgG toxoplasma positiva, IgM negativa",
    ]
    embarazo_proc = [
        "Ecografía obstétrica 12 semanas: LCN acorde, FCF 160 lpm",
        "Tamizaje combinado primer trimestre",
    ]

    # Scenario: PEDIATRIA (weight-based dosing, common labs)
    pediatria_meds = [
        "Amoxicilina 40 mg/kg/día VO cada 8 horas",
        "Paracetamol 10 mg/kg VO cada 6 horas PRN",
        "Salbutamol inhalado 2 puff cada 6 horas PRN",
    ]
    pediatria_labs = [
        "PCR 5 mg/L",
        "Hemograma Hb 12.0 g/dL",
        "Rx de tórax sin consolidaciones",
    ]
    pediatria_proc = [
        "Nebulización con salbutamol",
        "Educación a cuidadores sobre signos de alarma",
    ]

    # Select scenario-specific content if any of the scenario tags present
    meds_list = default_meds[:]
    labs_list = default_labs[:]
    proc_list = default_proc[:]

    if "CANCER" in ds:
        meds_list = cancer_meds
        labs_list = cancer_labs
        proc_list = cancer_proc
    elif "EMBARAZO" in ds:
        meds_list = embarazo_meds
        labs_list = embarazo_labs
        proc_list = embarazo_proc
    elif "PEDIATRIA" in ds or "PEDIATRÍA" in ds:
        meds_list = pediatria_meds
        labs_list = pediatria_labs
        proc_list = pediatria_proc

    def repeat_sentence(s: str, times: int) -> str:
        return " ".join([s] * times)

    doc_type = (payload.doc_type or "history").lower()

    if doc_type == "epicrisis":
        lines = [
            "EPICRISIS",
            repeat_sentence(f"Paciente con {' y '.join(ds)}. Ingreso por descompensación de patología de base.", L),
            "INGRESO: 2025-10-12 | EGRESO: 2025-10-18",
            f"DIAGNÓSTICO DE INGRESO: {'; '.join(ds)}",
            f"DIAGNÓSTICO DE EGRESO: {'; '.join(ds)}",
            "RESUMEN DE ESTANCIA: " + repeat_sentence(
                "Se realizaron estudios complementarios, ajuste de tratamiento según respuesta clínica. Evolución favorable, sin complicaciones mayores.",
                L,
            ),
            "INTERCONSULTAS: Nutrición, Trabajo social",
            "PROCEDIMIENTOS: " + ". ".join(proc_list) + ".",
            "EXÁMENES RELEVANTES: " + ". ".join(labs_list[: max(2, payload.labs)]) + ".",
            "TRATAMIENTO DURANTE ESTANCIA: " + ". ".join(meds_list[: max(2, payload.meds)]) + ".",
            "RECOMENDACIONES: Continuar manejo ambulatorio, control por consulta externa en 2 semanas, signos de alarma explicados.",
        ]
        return {"text": "\n".join(lines)}

    if doc_type == "hospitalization":
        lines = [
            "NOTA DE EVOLUCIÓN HOSPITALARIA",
            "DÍA 3 DE ESTANCIA",
            "SUBJETIVO: " + repeat_sentence("Refiere mejoría del dolor, tolera vía oral, sin fiebre.", L),
            "OBJETIVO: TA 128/78, FC 78, FR 18, Temp 36.7°C, SatO2 98% RA",
            "EXAMEN FÍSICO: " + repeat_sentence("Buen estado general, no signos de dificultad respiratoria, abdomen blando no doloroso.", L),
            f"VALORACIÓN: {'; '.join(ds)} en manejo hospitalario. Responde a medidas instauradas.",
            "PLAN: Continuar con tratamiento indicado, control de glucosas capilares AC/HS, hidratación oral, deambulación asistida.",
            "MEDICACIÓN ADMINISTRADA: " + ". ".join(meds_list[: max(2, payload.meds)]) + ".",
            "LABORATORIO DEL DÍA: " + ". ".join(labs_list[: max(3, payload.labs)]) + ".",
            "BALANCE HÍDRICO: Ingreso 1800 mL / Egreso 1600 mL (positivo 200 mL)",
        ]
        return {"text": "\n".join(lines)}

    # Default: Historia clínica (consulta externa)
    lines = [
        "HISTORIA CLÍNICA",
        f"ENCABEZADO: Paciente femenino de 54 años. Fecha: 2025-10-20.",
        "MOTIVO DE CONSULTA: Control de enfermedad crónica.",
        "ENFERMEDAD ACTUAL: " + repeat_sentence(
            "Paciente con evolución de varios años, refiere adherencia parcial. Últimos días con cifras tensionales elevadas y polidipsia.",
            L,
        ),
        "ANTECEDENTES: HTA hace 8 años, DM2 hace 5 años, apendicectomía 2008, alergia a penicilina.",
        "EXAMEN FÍSICO: TA 142/88, FC 82, FR 18, Temp 36.5°C, IMC 29 kg/m²; cardiopulmonar sin hallazgos patológicos, abdomen blando no doloroso.",
        f"IMPRESIÓN DIAGNÓSTICA: {'; '.join(ds)}.",
        "PLAN: Educación en dieta y ejercicio, ajuste farmacológico, solicitar laboratorios de control, evaluación por nutrición.",
        "MEDICAMENTOS: " + ". ".join(meds_list[: max(2, payload.meds)]) + ".",
        "LABORATORIO: " + ". ".join(labs_list[: max(3, payload.labs)]) + ".",
        "IMÁGEN: Rx de tórax previa sin cambios relevantes.",
        "OBSERVACIONES: Se entregan recomendaciones de signos de alarma y seguimiento en 4 semanas.",
        "FIRMA: Médico tratante CMP 123456",
    ]
    return {"text": "\n".join(lines)}
