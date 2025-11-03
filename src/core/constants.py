"""
System constants for the clinical evidence extraction engine.
"""
from typing import Dict, List
import os
import json


# Clinical section identifiers (defaults)
_DEFAULT_SECTION_TYPES = {
    "anamnesis": ["motivo de consulta", "anamnesis", "enfermedad actual", "historia de la enfermedad"],
    "medicacion": ["medicamentos", "prescripción", "fármacos", "tratamiento", "medicación", "farmacoterapia"],
    "laboratorio": ["laboratorio", "exámenes", "paraclínicos", "resultados", "laboratorios", "análisis"],
    "diagnostico": ["diagnóstico", "impresión", "dx", "cie-10", "diagnósticos", "impresión diagnóstica"],
    "procedimientos": ["procedimiento", "cirugía", "intervención", "procedimientos", "operación"],
    "signos_vitales": ["signos vitales", "sv", "vitales", "tensión arterial", "frecuencia"],
    "evolucion": ["evolución", "nota de evolución", "evolución clínica"],
    "plan": ["plan", "plan de manejo", "conducta", "recomendaciones"]
}


def _load_sections() -> Dict[str, List[str]]:
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cfg_path = os.path.join(base, "config", "sections.json")
    try:
        if os.path.exists(cfg_path):
            with open(cfg_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                # Validate basic shape
                if isinstance(data, dict):
                    return {k: list(v) for k, v in data.items() if isinstance(v, list)}
    except Exception:
        pass
    return _DEFAULT_SECTION_TYPES


SECTION_TYPES = _load_sections()

# Disease-specific date ranges (defaults, Spanish canonical codes)
_DEFAULT_DISEASE_PERIODS = {
    'VIH': {
        'start_offset_months': -12,  # 1 año antes
        'end_offset_months': 1,       # 1 mes después
        'reference_month': 1,         # Enero
        'reference_day': 31
    },
    'CANCER': {
        'start_offset_months': -12,
        'end_offset_months': 0,
        'reference_month': 1,
        'reference_day': 1
    },
    'ERC': {
        'start_offset_months': -6,   # Jul del año previo
        'end_offset_months': 6,      # Jun del año actual
        'reference_month': 6,
        'reference_day': 30
    },
    'ARTRITIS': {
        'start_offset_months': -6,
        'end_offset_months': 6,
        'reference_month': 6,
        'reference_day': 30
    }
}


def _load_disease_periods() -> Dict[str, Dict[str, int]]:
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cfg_path = os.path.join(base, "config", "disease_periods.json")
    try:
        if os.path.exists(cfg_path):
            with open(cfg_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
    except Exception:
        pass
    return _DEFAULT_DISEASE_PERIODS


DISEASE_PERIODS = _load_disease_periods()

# Medical unit conversions
UNIT_CONVERSIONS = {
    ("mg", "g"): 0.001,
    ("g", "mg"): 1000,
    ("mcg", "mg"): 0.001,
    ("mg", "mcg"): 1000,
    ("ml", "l"): 0.001,
    ("l", "ml"): 1000,
    ("mmol/l", "mg/dl"): "substance_specific",  # Requires molecular weight
    ("mg/dl", "mmol/l"): "substance_specific"
}

# Common medical abbreviations (Colombian context)
MEDICAL_ABBREVIATIONS = {
    "ASA": "ácido acetilsalicílico",
    "VO": "vía oral",
    "IV": "intravenoso",
    "IM": "intramuscular",
    "SC": "subcutáneo",
    "PO": "per os",
    "PRN": "por razón necesaria",
    "BID": "dos veces al día",
    "TID": "tres veces al día",
    "QID": "cuatro veces al día",
    "QD": "una vez al día",
    "HS": "hora de sueño",
    "AC": "antes de comidas",
    "PC": "después de comidas",
    "STAT": "inmediatamente",
    "UI": "unidades internacionales",
    "amp": "ampolla",
    "tab": "tableta",
    "cap": "cápsula",
    "gts": "gotas"
}

# Confidence thresholds
CONFIDENCE_THRESHOLDS = {
    "high": 0.9,
    "medium": 0.7,
    "low": 0.5,
    "regex_match": 0.95,
    "nlp_match": 0.8,
    "hybrid_agreement": 0.9,
    "fuzzy_match": 0.85
}

# Context window sizes
CONTEXT_WINDOW = {
    "default": {"left": 50, "right": 50},
    "medication": {"left": 100, "right": 100},
    "laboratory": {"left": 80, "right": 80},
    "procedure": {"left": 120, "right": 120},
    "temporal": {"left": 30, "right": 30}
}

# Supported languages
SUPPORTED_LANGUAGES = ["es", "es_CO"]  # Spanish, Colombian Spanish

# Model configurations
MODEL_CONFIGS = {
    "medications": {
        "model_name": "PlanTL-GOB-ES/bsc-bio-ehr-es-pharmaconer",
        "task": "token-classification",
        "cache_enabled": True
    },
    "med_attributes": {
        "model_name": "medspaner/roberta-es-clinical-trials-medic-attr-ner",
        "task": "token-classification",
        "cache_enabled": True
    },
    "temporal": {
        "model_name": "medspaner/roberta-es-clinical-trials-temporal-ner",
        "task": "token-classification",
        "cache_enabled": True
    },
    "general": {
        "model_name": "medspaner/roberta-es-clinical-trials-umls-7sgs-ner",
        "task": "token-classification",
        "cache_enabled": True
    },
    # New: negation/speculation
    "neg_spec": {
        "model_name": "medspaner/roberta-es-clinical-trials-neg-spec-ner",
        "task": "token-classification",
        "cache_enabled": True
    },
    # Optional CHEM models (guarded by thresholds/section/catalog checks)
    "chem_primary": {
        "model_name": "IIC/xlm-roberta-large-pharmaconer",
        "task": "token-classification",
        "cache_enabled": True
    },
    "chem_fallback": {
        "model_name": "IIC/mdeberta-v3-base-pharmaconer",
        "task": "token-classification",
        "cache_enabled": True
    },
    # Relation extraction (custom heads; placeholder config)
    "relations": {
        "model_name": "medspaner/bert-base-multilingual-cased-re-ct",
        "task": "relation-extraction",
        "cache_enabled": False  # custom head, implement later
    }
}

def _load_thresholds() -> dict:
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cfg_path = os.path.join(base, "config", "thresholds.json")
    defaults = {
        "med_attr_min_score": 0.70,
        "temporal_min_score": 0.55,
        "chem_min_score": 0.90,
        "chem_require_section": ["medicacion"],
        "chem_require_catalog": True,
        "agreement_bonus": 0.10,
        "relation_bonus": 0.10,
        "speculation_penalty": 0.80,
    }
    try:
        if os.path.exists(cfg_path):
            with open(cfg_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return {**defaults, **data}
    except Exception:
        return defaults
    return defaults

# Thresholds and fusion parameters (subject to calibration)
THRESHOLDS = _load_thresholds()

# Validation rule types
VALIDATION_RULE_TYPES = [
    "temporal_consistency",
    "dose_range",
    "gender_specific",
    "disease_specific",
    "interaction_check",
    "duplicate_detection"
]

# Default configuration values
DEFAULT_CONFIG = {
    "batch_size": 32,
    "max_document_length": 10000,
    "confidence_threshold": 0.7,
    "enable_caching": True,
    "cache_ttl_seconds": 3600,
    "max_context_length": 200,
    "enable_validation": True,
    "parallel_processing": True,
    "log_level": "INFO"
}

# Exclusion settings for RegexEngine
EXCLUSION_SETTINGS = {
    "scope": "sentence",  # options: "context", "sentence", "window"
    "window": {"left": 50, "right": 50},  # used when scope == "window"
}
