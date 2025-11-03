#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Spanish Clinical NLP Benchmarks

This script categorizes Spanish clinical NLP models by role and benchmarks them on robust, synthetic gold data.
Roles covered:
- mlm (masked language modeling)
- ner_umls7 (ANAT, CHEM, DEVI, DISO, LIVB, PHYS, PROC)
- ner_disease (DISO)
- ner_pharmaconer (CHEM-like)
- ner_neg_spec (Neg_cue, Negated, Spec_cue, Speculated)
- ner_temporal (Age, Date, Duration, Frequency, Time)
- ner_medic_attr (Dose, Form, Route, Contraindicated)
- text_classification_cares (Body, Columna, Musculoskeletal, Neuro)
- relation_extraction (skipped with explanation)
- spacy (speed baseline)

Outputs:
- Pretty-printed console summary per role/model
- JSON file at benchmarks/report.json with metrics

Requirements:
- transformers, torch (already in repo requirements)
- Optional: spacy with models `es_core_news_lg` and/or `es_dep_news_trf` (install separately)

Note: For some models (e.g., relation extraction architectures), loading may fail without custom libraries. These are skipped with a message.
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Tuple, Optional

# Hugging Face
from transformers import (
    pipeline,
    AutoTokenizer,
    AutoModelForMaskedLM,
    AutoModelForTokenClassification,
    AutoModelForSequenceClassification,
)
from transformers.pipelines import TokenClassificationPipeline

# Load .env for HF tokens etc.
try:
    from dotenv import load_dotenv  # type: ignore
    load_dotenv()
except Exception:
    pass

# Optional spaCy
try:
    import spacy  # type: ignore
except Exception:  # noqa: S110
    spacy = None  # pragma: no cover

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
REPORT_PATH = os.path.join(THIS_DIR, "report.json")


# ------------------------------
# Model catalog by role
# ------------------------------
MODELS_BY_ROLE: Dict[str, List[str]] = {
    # Base encoders for MLM
    "mlm": [
        "PlanTL-GOB-ES/roberta-base-biomedical-clinical-es",
        "PlanTL-GOB-ES/longformer-base-4096-biomedical-clinical-es",
        # General Spanish biomedical base (optional)
        "PlanTL-GOB-ES/roberta-base-bne",
        # General Spanish BETO baseline
        "dccuchile/bert-base-spanish-wwm-uncased",
    ],
    # UMLS 7 semantic groups
    "ner_umls7": [
        "medspaner/roberta-es-clinical-trials-umls-7sgs-ner",
    ],
    # Diseases (various corpora)
    "ner_disease": [
        "IIC/mdeberta-v3-base-distemist",
        "IIC/bsc-bio-ehr-es-socialdisner",
        "IIC/xlm-roberta-large-cantemist",
        "IIC/XLM_R_Galen-cantemist",  # may require availability; will report if missing
    ],
    # Pharmaconer-like (medications, proteins, etc.)
    "ner_pharmaconer": [
        "IIC/xlm-roberta-large-pharmaconer",
        "IIC/mdeberta-v3-base-pharmaconer",
        "ccarvajal-reyes/beto-prescripciones-medicas",  # prescription NER
    ],
    # Negation/speculation NER
    "ner_neg_spec": [
        "medspaner/roberta-es-clinical-trials-neg-spec-ner",
    ],
    # Temporal expressions
    "ner_temporal": [
        "medspaner/roberta-es-clinical-trials-temporal-ner",
    ],
    # Medication attributes
    "ner_medic_attr": [
        "medspaner/roberta-es-clinical-trials-medic-attr-ner",
        "PlanTL-GOB-ES/bsc-bio-ehr-es-pharmaconer",  # labels Dose/Form/Route/Contraindicated
    ],
    # Text classification - CARES area
    "text_classification_cares": [
        "IIC/roberta-large-bne-caresA",
    ],
    # Relation extraction (requires custom heads; we mark as skipped in runtime)
    "relation_extraction": [
        "medspaner/bert-base-multilingual-cased-re-ct",
        "medspaner/dccuchile-bert-base-spanish-wwm-uncased-re-ct",
    ],
    # spaCy baselines (speed only, optional)
    "spacy": [
        "es_core_news_lg",
        "es_dep_news_trf",
    ],
}


# ------------------------------
# Robust synthetic gold data
# ------------------------------
@dataclass
class Span:
    start: int
    end: int
    label: str


@dataclass
class GoldSample:
    text: str
    spans: List[Span]


def spans_of(text: str, mentions: List[Tuple[str, str]]) -> List[Span]:
    """Create spans by finding substrings. If multiple occurrences, uses the first non-overlapping index left-to-right."""
    taken: List[Tuple[int, int]] = []
    out: List[Span] = []
    cursor = 0
    for surface, label in mentions:
        idx = text.find(surface, cursor)
        if idx < 0:
            # fallback: search from start, ensure not overlapping taken
            idx = text.find(surface)
        if idx < 0:
            raise ValueError(f"Surface '{surface}' not found in: {text}")
        span = (idx, idx + len(surface))
        # avoid overlaps
        while any(not (span[1] <= s or span[0] >= e) for (s, e) in taken):
            idx = text.find(surface, span[0] + 1)
            if idx < 0:
                raise ValueError(f"No non-overlapping position for '{surface}' in: {text}")
            span = (idx, idx + len(surface))
        taken.append(span)
        out.append(Span(span[0], span[1], label))
        cursor = span[1]
    return out


# Unified labels across roles
UMLS7 = ["ANAT", "CHEM", "DEVI", "DISO", "LIVB", "PHYS", "PROC"]
TEMPORAL = ["Age", "Date", "Duration", "Frequency", "Time"]
NEG_SPEC = ["Neg_cue", "Negated", "Spec_cue", "Speculated"]
MEDIC_ATTR = ["Dose", "Form", "Route", "Contraindicated"]


def build_demo_data() -> Dict[str, List[GoldSample]]:
    data: Dict[str, List[GoldSample]] = {
        # UMLS7 multi-entity sentences
        "ner_umls7": [
            GoldSample(
                text=(
                    "Paciente masculino de 55 años con dolor torácico y respiración acelerada. "
                    "Se observó catéter en arteria coronaria y se programó cirugía de bypass. "
                    "Se administró ibuprofeno."
                ),
                spans=spans_of(
                    (
                        "Paciente masculino de 55 años con dolor torácico y respiración acelerada. "
                        "Se observó catéter en arteria coronaria y se programó cirugía de bypass. "
                        "Se administró ibuprofeno."
                    ),
                    [
                        ("Paciente", "LIVB"),
                        ("dolor torácico", "DISO"),
                        ("respiración", "PHYS"),
                        ("catéter", "DEVI"),
                        ("arteria coronaria", "ANAT"),
                        ("cirugía", "PROC"),
                        ("ibuprofeno", "CHEM"),
                    ],
                ),
            ),
            GoldSample(
                text=(
                    "La biopsia del pulmón confirmó cáncer de pulmón; se colocó catéter venoso central."
                ),
                spans=spans_of(
                    "La biopsia del pulmón confirmó cáncer de pulmón; se colocó catéter venoso central.",
                    [
                        ("biopsia", "PROC"),
                        ("pulmón", "ANAT"),
                        ("cáncer de pulmón", "DISO"),
                        ("catéter", "DEVI"),
                    ],
                ),
            ),
        ],
        # Disease NER
        "ner_disease": [
            GoldSample(
                text=(
                    "El paciente presenta diabetes mellitus tipo 2, hipertensión arterial y cáncer de pulmón."
                ),
                spans=spans_of(
                    "El paciente presenta diabetes mellitus tipo 2, hipertensión arterial y cáncer de pulmón.",
                    [
                        ("diabetes mellitus tipo 2", "DISO"),
                        ("hipertensión arterial", "DISO"),
                        ("cáncer de pulmón", "DISO"),
                    ],
                ),
            ),
            GoldSample(
                text="Niega fiebre, pero refiere dolor lumbar crónico.",
                spans=spans_of(
                    "Niega fiebre, pero refiere dolor lumbar crónico.",
                    [("fiebre", "DISO"), ("dolor lumbar", "DISO")],
                ),
            ),
        ],
        # Pharmaconer-like (CHEM)
        "ner_pharmaconer": [
            GoldSample(
                text=("Se indicó paracetamol y luego ibuprofeno para el dolor."),
                spans=spans_of(
                    "Se indicó paracetamol y luego ibuprofeno para el dolor.",
                    [("paracetamol", "CHEM"), ("ibuprofeno", "CHEM")],
                ),
            ),
            GoldSample(
                text=("Alergia conocida a penicilina; evitar amoxicilina."),
                spans=spans_of(
                    "Alergia conocida a penicilina; evitar amoxicilina.",
                    [("penicilina", "CHEM"), ("amoxicilina", "CHEM")],
                ),
            ),
        ],
        # Negation/Speculation
        "ner_neg_spec": [
            GoldSample(
                text=("No presenta fiebre ni tos; posiblemente infección viral leve."),
                spans=spans_of(
                    "No presenta fiebre ni tos; posiblemente infección viral leve.",
                    [
                        ("No", "Neg_cue"),
                        ("fiebre", "Negated"),
                        ("tos", "Negated"),
                        ("posiblemente", "Spec_cue"),
                        ("infección viral", "Speculated"),
                    ],
                ),
            ),
            GoldSample(
                text=("Sin dolor torácico, pero quizá disnea de esfuerzo."),
                spans=spans_of(
                    "Sin dolor torácico, pero quizá disnea de esfuerzo.",
                    [
                        ("Sin", "Neg_cue"),
                        ("dolor torácico", "Negated"),
                        ("quizá", "Spec_cue"),
                        ("disnea", "Speculated"),
                    ],
                ),
            ),
        ],
        # Temporal expressions
        "ner_temporal": [
            GoldSample(
                text=("Varón de 65 años, cita el 12/09/2025 a las 08:30; dolor desde hace 3 días, cada 8 horas."),
                spans=spans_of(
                    "Varón de 65 años, cita el 12/09/2025 a las 08:30; dolor desde hace 3 días, cada 8 horas.",
                    [
                        ("65 años", "Age"),
                        ("12/09/2025", "Date"),
                        ("08:30", "Time"),
                        ("3 días", "Duration"),
                        ("cada 8 horas", "Frequency"),
                    ],
                ),
            ),
            GoldSample(
                text=("Mujer de 34 años; tratamiento por 2 semanas; control el 01-12-2025."),
                spans=spans_of(
                    "Mujer de 34 años; tratamiento por 2 semanas; control el 01-12-2025.",
                    [
                        ("34 años", "Age"),
                        ("2 semanas", "Duration"),
                        ("01-12-2025", "Date"),
                    ],
                ),
            ),
        ],
        # Medication attributes
        "ner_medic_attr": [
            GoldSample(
                text=("Paracetamol 1 g VO cada 8 h; ibuprofeno 400 mg IV. Aspirina contraindicada."),
                spans=spans_of(
                    "Paracetamol 1 g VO cada 8 h; ibuprofeno 400 mg IV. Aspirina contraindicada.",
                    [
                        ("1 g", "Dose"),
                        ("VO", "Route"),
                        ("cada 8 h", "Frequency"),  # for temporal models; medic-attr uses Dose/Form/Route/Contraindicated
                        ("400 mg", "Dose"),
                        ("IV", "Route"),
                        ("Aspirina", "Contraindicated"),
                    ],
                ),
            ),
            GoldSample(
                text=("Metformina 850 mg comprimidos; omeprazol cápsulas."),
                spans=spans_of(
                    "Metformina 850 mg comprimidos; omeprazol cápsulas.",
                    [
                        ("850 mg", "Dose"),
                        ("comprimidos", "Form"),
                        ("cápsulas", "Form"),
                    ],
                ),
            ),
        ],
        # Text classification (CARES areas)
        "text_classification_cares": [],  # handled separately below
        # MLM masked sentences
        "mlm": [],  # handled separately below
    }

    return data


# CARES classification demo data
CARES_DEMO: List[Tuple[str, str]] = [
    ("Dolor cervical con irradiación a hombro y rigidez en la columna.", "Columna"),
    ("Hipoestesia en mano derecha y debilidad muscular.", "Neuro"),
    ("Dolor generalizado en extremidades, mialgias y artralgias.", "Musculoskeletal"),
    ("Contusión en pared torácica y abdomen, hematomas en el cuerpo.", "Body"),
]

# MLM masked sentences (expected token list should be among top-5 ideally)
MLM_DEMO: List[Tuple[str, List[str]]] = [
    ("El único antecedente personal a reseñar era la <mask> arterial.", ["hipertensión", "Hipertensión"]),
    ("Se administró <mask> 400 mg para el dolor.", ["ibuprofeno", "paracetamol"]),
]


# ------------------------------
# Utility: unified label mapping per model family
# ------------------------------

def normalize_label(raw: str) -> str:
    # Remove BIO prefixes
    if raw.startswith("B-") or raw.startswith("I-"):
        raw = raw[2:]
    return raw


def label_map_for_model(model_id: str) -> Dict[str, str]:
    """Map model-specific labels to unified labels used by our gold.
    Unknown labels map to themselves except 'O' which remains 'O'.
    """
    base_map: Dict[str, str] = {
        "O": "O",
    }

    # UMLS7 direct mapping
    for lab in UMLS7:
        base_map[lab] = lab

    # Temporal direct mapping
    for lab in TEMPORAL:
        base_map[lab] = lab

    # Neg/Spec direct mapping
    for lab in NEG_SPEC:
        base_map[lab] = lab

    # Medication attributes
    for lab in MEDIC_ATTR:
        base_map[lab] = lab

    # Pharmaconer families
    if "pharmaconer" in model_id.lower():
        base_map.update(
            {
                "NORMALIZABLES": "CHEM",
                "NO_NORMALIZABLES": "O",
                "PROTEINAS": "CHEM",
                # Sometimes models use English keys
                "CHEMICAL": "CHEM",
            }
        )

    # Disease-only corpora
    base_map.update(
        {
            "ENFERMEDAD": "DISO",
            "MORFOLOGIA_NEOPLASIA": "DISO",
        }
    )

    return base_map


# ------------------------------
# NER evaluation
# ------------------------------

def aggregate_token_spans(p: Dict[str, Any]) -> Tuple[int, int, str]:
    # Transformers simple aggregation returns entity_group; if not present, fallback to 'entity'
    start = int(p.get("start"))
    end = int(p.get("end"))
    label = p.get("entity_group") or p.get("entity") or "O"
    return start, end, label


def map_pred_labels(preds: List[Dict[str, Any]], model_id: str) -> List[Span]:
    mp = label_map_for_model(model_id)
    out: List[Span] = []
    for p in preds:
        s, e, lab = aggregate_token_spans(p)
        lab = normalize_label(lab)
        lab = mp.get(lab, lab)
        if lab == "O":
            continue
        out.append(Span(s, e, lab))
    return out


def exact_match(a: Span, b: Span) -> bool:
    return a.start == b.start and a.end == b.end and a.label == b.label


def iou(span1: Span, span2: Span) -> float:
    inter = max(0, min(span1.end, span2.end) - max(span1.start, span2.start))
    union = (span1.end - span1.start) + (span2.end - span2.start) - inter
    return inter / union if union > 0 else 0.0


def evaluate_spans(pred: List[Span], gold: List[Span], iou_threshold: float = 1.0) -> Dict[str, float]:
    matched_pred = set()
    matched_gold = set()
    for i, p in enumerate(pred):
        for j, g in enumerate(gold):
            if j in matched_gold:
                continue
            if p.label != g.label:
                continue
            score = iou(p, g)
            if score >= iou_threshold:
                matched_pred.add(i)
                matched_gold.add(j)
                break
    tp = len(matched_pred)
    fp = len(pred) - tp
    fn = len(gold) - len(matched_gold)
    prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0.0
    return {"precision": prec, "recall": rec, "f1": f1, "tp": tp, "fp": fp, "fn": fn}


def run_ner_role(role: str, models: List[str], data: List[GoldSample]) -> Dict[str, Any]:
    results: Dict[str, Any] = {}
    for model_id in models:
        try:
            clf = pipeline(
                "token-classification",
                model=AutoModelForTokenClassification.from_pretrained(model_id),
                tokenizer=AutoTokenizer.from_pretrained(model_id),
                aggregation_strategy="simple",
            )
        except Exception as e:  # noqa: S110
            results[model_id] = {"error": f"load_failed: {e}"}
            continue
        strict_metrics = []
        loose_metrics = []
        for sample in data:
            preds = clf(sample.text)
            mapped = map_pred_labels(preds, model_id)
            strict = evaluate_spans(mapped, sample.spans, iou_threshold=1.0)
            loose = evaluate_spans(mapped, sample.spans, iou_threshold=0.5)
            strict_metrics.append(strict)
            loose_metrics.append(loose)
        def avg(ms: List[Dict[str, float]]) -> Dict[str, float]:
            if not ms:
                return {"precision": 0.0, "recall": 0.0, "f1": 0.0, "tp": 0.0, "fp": 0.0, "fn": 0.0}
            keys = ["precision", "recall", "f1", "tp", "fp", "fn"]
            return {k: float(sum(m[k] for m in ms) / len(ms)) for k in keys}
        results[model_id] = {
            "strict": avg(strict_metrics),
            "loose_iou_0_5": avg(loose_metrics),
        }
    return results


# ------------------------------
# MLM evaluation
# ------------------------------

def run_mlm_role(models: List[str], data: List[Tuple[str, List[str]]]) -> Dict[str, Any]:
    results: Dict[str, Any] = {}
    for model_id in models:
        try:
            clf = pipeline(
                "fill-mask",
                model=AutoModelForMaskedLM.from_pretrained(model_id),
                tokenizer=AutoTokenizer.from_pretrained(model_id),
                top_k=5,
            )
        except Exception as e:  # noqa: S110
            results[model_id] = {"error": f"load_failed: {e}"}
            continue
        acc_top1 = 0
        acc_top5 = 0
        mask_tok = getattr(clf.tokenizer, "mask_token", None)
        if not mask_tok:
            results[model_id] = {"error": "no_mask_token_in_tokenizer"}
            continue
        for sent, expected in data:
            # Normalize demo sentence to the model's mask token
            norm_sent = sent.replace("<mask>", mask_tok).replace("[MASK]", mask_tok)
            preds = clf(norm_sent)
            top_tokens = [p["token_str"].strip() for p in preds]
            if any(t in expected for t in [top_tokens[0]]):
                acc_top1 += 1
            if any(t in expected for t in top_tokens):
                acc_top5 += 1
        n = len(data)
        results[model_id] = {
            "top1_acc": acc_top1 / n if n else 0.0,
            "top5_acc": acc_top5 / n if n else 0.0,
        }
    return results


# ------------------------------
# Text classification evaluation
# ------------------------------

def run_text_classification(models: List[str], data: List[Tuple[str, str]]) -> Dict[str, Any]:
    results: Dict[str, Any] = {}
    for model_id in models:
        try:
            clf = pipeline(
                "text-classification",
                model=AutoModelForSequenceClassification.from_pretrained(model_id),
                tokenizer=AutoTokenizer.from_pretrained(model_id),
                top_k=1,
                truncation=True,
            )
        except Exception as e:  # noqa: S110
            results[model_id] = {"error": f"load_failed: {e}"}
            continue
        correct = 0
        # Build id->friendly mapping if available
        id_to_friendly: Dict[int, str] = {}
        try:
            l2i = getattr(clf.model.config, "label2id", None)
            if isinstance(l2i, dict):
                id_to_friendly = {int(v): k for k, v in l2i.items() if isinstance(v, int)}
        except Exception:
            id_to_friendly = {}
        for txt, gold_label in data:
            pred = clf(txt)
            if isinstance(pred, list) and pred and isinstance(pred[0], dict):
                raw_label = pred[0].get("label")
            else:
                raw_label = None
            friendly = None
            if isinstance(raw_label, str) and raw_label.startswith("LABEL_"):
                try:
                    idx = int(raw_label.split("_")[-1])
                    friendly = id_to_friendly.get(idx)
                except Exception:
                    friendly = None
            # Fall back to raw label if mapping not available
            final_label = friendly or raw_label
            correct += 1 if final_label == gold_label else 0
        n = len(data)
        results[model_id] = {"accuracy": correct / n if n else 0.0}
    return results


# ------------------------------
# spaCy speed baseline
# ------------------------------

def run_spacy_speed(models: List[str]) -> Dict[str, Any]:
    results: Dict[str, Any] = {}
    if spacy is None:
        return {"error": "spacy_not_installed"}
    long_text = (
        " ".join(
            [
                "El paciente presenta dolor lumbar crónico desde hace 3 meses.",
                "Se indicó ibuprofeno 400 mg VO cada 8 horas.",
                "Sin fiebre ni tos, posiblemente infección viral leve.",
                "Cita el 12/09/2025 a las 08:30.",
            ]
        )
        * 1000
    )
    for pkg in models:
        try:
            nlp = spacy.load(pkg)
        except Exception as e:  # noqa: S110
            results[pkg] = {"error": f"load_failed: {e}"}
            continue
        t0 = time.time()
        doc = nlp(long_text)
        elapsed = time.time() - t0
        results[pkg] = {
            "seconds": elapsed,
            "tokens": len(doc),
            "tokens_per_second": len(doc) / elapsed if elapsed > 0 else 0.0,
            "components": list(nlp.pipe_names),
        }
    return results


# ------------------------------
# Orchestrator
# ------------------------------

def main() -> None:
    print("Building demo data...")
    gold = build_demo_data()

    report: Dict[str, Any] = {"roles": {}, "skipped": {}}

    # MLM
    print("\n[Role] mlm")
    mlm_res = run_mlm_role(MODELS_BY_ROLE["mlm"], MLM_DEMO)
    report["roles"]["mlm"] = mlm_res
    for mid, res in mlm_res.items():
        print(f"- {mid}: {res}")

    # NER roles
    for role in [
        "ner_umls7",
        "ner_disease",
        "ner_pharmaconer",
        "ner_neg_spec",
        "ner_temporal",
        "ner_medic_attr",
    ]:
        print(f"\n[Role] {role}")
        data = gold.get(role, [])
        res = run_ner_role(role, MODELS_BY_ROLE[role], data)
        report["roles"][role] = res
        for mid, r in res.items():
            print(f"- {mid}: {r}")

    # Text classification (CARES)
    print("\n[Role] text_classification_cares")
    cares_res = run_text_classification(MODELS_BY_ROLE["text_classification_cares"], CARES_DEMO)
    report["roles"]["text_classification_cares"] = cares_res
    for mid, r in cares_res.items():
        print(f"- {mid}: {r}")

    # Relation Extraction - skipped (requires custom model classes)
    print("\n[Role] relation_extraction")
    report["roles"]["relation_extraction"] = {
        "note": "Skipped at runtime; models declare custom heads (BertForRelationExtraction). Requires the specific library to evaluate."
    }
    print("- skipped: requires custom heads not in vanilla transformers")

    # spaCy speed
    print("\n[Role] spacy (speed baseline)")
    spacy_res = run_spacy_speed(MODELS_BY_ROLE["spacy"]) if MODELS_BY_ROLE.get("spacy") else {}
    report["roles"]["spacy"] = spacy_res
    if isinstance(spacy_res, dict):
        for mid, r in spacy_res.items():
            print(f"- {mid}: {r}")

    # Save JSON report
    os.makedirs(THIS_DIR, exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"\nSaved report to: {REPORT_PATH}")


if __name__ == "__main__":
    main()
