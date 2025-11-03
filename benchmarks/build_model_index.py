#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Build a consolidated JSON index of Spanish clinical NLP models combining:
- Roles/categories
- Descriptions and capabilities (curated from models.txt and spicy.txt)
- NER label sets (when applicable)
- Benchmark results (loaded from benchmarks/report.json)

Also optionally generates comparative graphs per role (requires matplotlib). If matplotlib
is unavailable, plotting is skipped without failing the run.
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
REPORT_PATH = os.path.join(THIS_DIR, "report.json")
INDEX_PATH = os.path.join(THIS_DIR, "model_index.json")
FIG_DIR = os.path.join(THIS_DIR, "figures")

# Try to import matplotlib for plotting (optional)
try:
    import matplotlib.pyplot as plt  # type: ignore
except Exception:
    plt = None  # type: ignore

# Reuse unified label sets from the benchmark design
UMLS7 = ["ANAT", "CHEM", "DEVI", "DISO", "LIVB", "PHYS", "PROC"]
TEMPORAL = ["Age", "Date", "Duration", "Frequency", "Time"]
NEG_SPEC = ["Neg_cue", "Negated", "Spec_cue", "Speculated"]
MEDIC_ATTR = ["Dose", "Form", "Route", "Contraindicated"]

# Catalog: roles and models
MODELS_BY_ROLE: Dict[str, List[str]] = {
    "mlm": [
        "PlanTL-GOB-ES/roberta-base-biomedical-clinical-es",
        "PlanTL-GOB-ES/longformer-base-4096-biomedical-clinical-es",
        "PlanTL-GOB-ES/roberta-base-bne",
        "dccuchile/bert-base-spanish-wwm-uncased",
    ],
    "ner_umls7": [
        "medspaner/roberta-es-clinical-trials-umls-7sgs-ner",
    ],
    "ner_disease": [
        "IIC/mdeberta-v3-base-distemist",
        "IIC/bsc-bio-ehr-es-socialdisner",
        "IIC/xlm-roberta-large-cantemist",
        "IIC/XLM_R_Galen-cantemist",
    ],
    "ner_pharmaconer": [
        "IIC/xlm-roberta-large-pharmaconer",
        "IIC/mdeberta-v3-base-pharmaconer",
        "ccarvajal-reyes/beto-prescripciones-medicas",
    ],
    "ner_neg_spec": [
        "medspaner/roberta-es-clinical-trials-neg-spec-ner",
    ],
    "ner_temporal": [
        "medspaner/roberta-es-clinical-trials-temporal-ner",
    ],
    "ner_medic_attr": [
        "medspaner/roberta-es-clinical-trials-medic-attr-ner",
        "PlanTL-GOB-ES/bsc-bio-ehr-es-pharmaconer",
    ],
    "text_classification_cares": [
        "IIC/roberta-large-bne-caresA",
    ],
    "relation_extraction": [
        "medspaner/bert-base-multilingual-cased-re-ct",
        "medspaner/dccuchile-bert-base-spanish-wwm-uncased-re-ct",
    ],
    "spacy": [
        "es_core_news_lg",
        "es_dep_news_trf",
    ],
}

# Curated descriptions and capabilities (from models.txt & spicy.txt)
DESC: Dict[str, Dict[str, Any]] = {
    # MLM / encoders
    "PlanTL-GOB-ES/roberta-base-biomedical-clinical-es": {
        "description": "Spanish biomedical-clinical RoBERTa (MLM), intended for fine-tuning on NER/CLS.",
        "capabilities": ["MLM", "Encoder for downstream tasks"],
        "language": "Spanish",
        "license": "unknown",
    },
    "PlanTL-GOB-ES/longformer-base-4096-biomedical-clinical-es": {
        "description": "Longformer (4096) Spanish biomedical-clinical; long-doc MLM; gated access.",
        "capabilities": ["MLM", "Long document handling"],
        "language": "Spanish",
        "license": "unknown",
        "notes": "Gated model; requires authentication.",
    },
    "PlanTL-GOB-ES/roberta-base-bne": {
        "description": "PlanTL-GOB-ES roberta-base-bne (general Spanish).",
        "capabilities": ["MLM", "Encoder for downstream tasks"],
        "language": "Spanish",
        "license": "unknown",
    },
    "dccuchile/bert-base-spanish-wwm-uncased": {
        "description": "BETO: Spanish BERT (uncased), general-domain encoder.",
        "capabilities": ["MLM", "Encoder for downstream tasks"],
        "language": "Spanish",
        "license": "unknown",
    },
    # UMLS7
    "medspaner/roberta-es-clinical-trials-umls-7sgs-ner": {
        "description": "NER for UMLS 7 semantic groups in Spanish clinical trials (ANAT, CHEM, DEVI, DISO, LIVB, PHYS, PROC).",
        "capabilities": ["NER"],
        "labels": UMLS7,
        "language": "Spanish",
        "license": "cc-by-nc-4.0",
    },
    # Disease
    "IIC/mdeberta-v3-base-distemist": {
        "description": "NER (DISEASE) finetuned on DisTEMIST; reported F1 ~0.808.",
        "capabilities": ["NER"],
        "labels": ["DISO"],
        "language": "Spanish",
        "license": "mit",
    },
    "IIC/bsc-bio-ehr-es-socialdisner": {
        "description": "NER (DISEASE) finetuned on SocialDisNER; reported F1 ~0.921.",
        "capabilities": ["NER"],
        "labels": ["DISO"],
        "language": "Spanish",
        "license": "mit",
    },
    "IIC/xlm-roberta-large-cantemist": {
        "description": "Cantemist NER (neoplasia morphology); reported F1 ~0.904.",
        "capabilities": ["NER"],
        "labels": ["MORFOLOGIA_NEOPLASIA"],
        "language": "Spanish",
        "license": "cc-by-nc-4.0",
    },
    "IIC/XLM_R_Galen-cantemist": {
        "description": "Cantemist NER (XLM_R_Galen variant); reported F1 ~0.898.",
        "capabilities": ["NER"],
        "labels": ["MORFOLOGIA_NEOPLASIA"],
        "language": "Spanish",
        "license": "cc-by-nc-4.0",
    },
    # Pharmaconer
    "IIC/xlm-roberta-large-pharmaconer": {
        "description": "NER trained on Pharmaconer (chemical/pharmacological entities).",
        "capabilities": ["NER"],
        "labels": ["CHEM"],
        "language": "Spanish",
        "license": "cc-by-nc-4.0",
    },
    "IIC/mdeberta-v3-base-pharmaconer": {
        "description": "mDeBERTa-v3 finetuned on Pharmaconer; reported F1 ~0.922.",
        "capabilities": ["NER"],
        "labels": ["CHEM"],
        "language": "Spanish",
        "license": "mit",
    },
    "ccarvajal-reyes/beto-prescripciones-medicas": {
        "description": "Prescription NER on Spanish medical prescriptions (labels per model card, generic).",
        "capabilities": ["NER"],
        "labels": ["custom"],
        "language": "Spanish",
        "license": "unknown",
    },
    # Neg/Spec
    "medspaner/roberta-es-clinical-trials-neg-spec-ner": {
        "description": "NER for negation/speculation cues and scopes in Spanish clinical trials.",
        "capabilities": ["NER"],
        "labels": NEG_SPEC,
        "language": "Spanish",
        "license": "cc-by-nc-4.0",
    },
    # Temporal
    "medspaner/roberta-es-clinical-trials-temporal-ner": {
        "description": "NER for temporal expressions (Age, Date, Duration, Frequency, Time).",
        "capabilities": ["NER"],
        "labels": TEMPORAL,
        "language": "Spanish",
        "license": "cc-by-nc-4.0",
    },
    # Medication attributes
    "medspaner/roberta-es-clinical-trials-medic-attr-ner": {
        "description": "NER for medication attributes (Dose, Form, Route, Contraindicated).",
        "capabilities": ["NER"],
        "labels": MEDIC_ATTR,
        "language": "Spanish",
        "license": "cc-by-nc-4.0",
    },
    "PlanTL-GOB-ES/bsc-bio-ehr-es-pharmaconer": {
        "description": "Token classification variant; may not target medication attributes directly.",
        "capabilities": ["NER"],
        "labels": ["O", "B-*/I-* (pharmaconer)", "CHEM-like"],
        "language": "Spanish",
        "license": "unknown",
    },
    # Text classification
    "IIC/roberta-large-bne-caresA": {
        "description": "CARES Area text classifier (Body, Columna, Musculoskeletal, Neuro); reported F1 ~0.992.",
        "capabilities": ["TextClassification"],
        "labels": ["Body", "Columna", "Musculoskeletal", "Neuro"],
        "language": "Spanish",
        "license": "apache-2.0",
    },
    # Relation extraction (skipped)
    "medspaner/bert-base-multilingual-cased-re-ct": {
        "description": "Relation extraction on Spanish clinical trials (custom RE head).",
        "capabilities": ["RelationExtraction"],
        "labels": ["various RE types (intervention, temporal, neg/spec)", "custom"],
        "language": "Spanish",
        "license": "cc-by-nc-4.0",
    },
    "medspaner/dccuchile-bert-base-spanish-wwm-uncased-re-ct": {
        "description": "Relation extraction with Spanish BETO backbone (custom RE head).",
        "capabilities": ["RelationExtraction"],
        "labels": ["various RE types", "custom"],
        "language": "Spanish",
        "license": "cc-by-nc-4.0",
    },
    # Encoders only (from models.txt)
    "IIC/RigoBERTa-Clinical": {
        "description": "Encoder (XLM-RoBERTa) domain-adapted to Spanish clinical text; intended for downstream tasks.",
        "capabilities": ["Encoder"],
        "language": "Spanish",
        "license": "rigoclinical-nc",
    },
    # spaCy pipelines
    "es_core_news_lg": {
        "description": "spaCy large Spanish pipeline with vectors; NER labels LOC, MISC, ORG, PER.",
        "capabilities": ["Tokenization", "PoS", "Morph", "Parser", "NER", "Lemmatizer"],
        "labels": ["LOC", "MISC", "ORG", "PER"],
        "language": "Spanish",
        "license": "GNU GPL 3.0",
        "components": [
            "tok2vec", "morphologizer", "parser", "attribute_ruler", "lemmatizer", "ner"
        ],
    },
    "es_dep_news_trf": {
        "description": "spaCy transformer-based Spanish pipeline (no NER by default).",
        "capabilities": ["Transformer", "Morph", "Parser", "Lemmatizer"],
        "labels": [],
        "language": "Spanish",
        "license": "GNU GPL 3.0",
        "components": [
            "transformer", "morphologizer", "parser", "attribute_ruler", "lemmatizer"
        ],
    },
}


def load_report() -> Dict[str, Any]:
    if not os.path.exists(REPORT_PATH):
        return {"roles": {}}
    with open(REPORT_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def build_index() -> Dict[str, Any]:
    report = load_report()
    roles_results: Dict[str, Dict[str, Any]] = report.get("roles", {})

    # Collect every model id mentioned in roles mapping + curated DESC-only entries
    model_ids: Dict[str, Dict[str, Any]] = {}

    # Seed from roles mapping
    for role, ids in MODELS_BY_ROLE.items():
        for mid in ids:
            if mid not in model_ids:
                model_ids[mid] = {"id": mid, "roles": set()}
            model_ids[mid]["roles"].add(role)

    # Include curated-only entries (e.g., IIC/RigoBERTa-Clinical)
    for mid in DESC.keys():
        if mid not in model_ids:
            model_ids[mid] = {"id": mid, "roles": set()}

    # Build the index list
    index: List[Dict[str, Any]] = []

    for mid, rec in sorted(model_ids.items(), key=lambda kv: kv[0].lower()):
        roles = sorted(list(rec["roles"]))
        meta = DESC.get(mid, {})
        entry: Dict[str, Any] = {
            "id": mid,
            "roles": roles,
            "description": meta.get("description"),
            "capabilities": meta.get("capabilities", []),
            "labels": meta.get("labels"),
            "language": meta.get("language", "Spanish"),
            "license": meta.get("license"),
        }
        # spaCy components
        if "components" in meta:
            entry["components"] = meta["components"]
        # Per-role benchmark results
        per_role: Dict[str, Any] = {}
        for role in roles:
            role_results = roles_results.get(role, {})
            res = role_results.get(mid)
            if res is not None:
                per_role[role] = res
        # If model has no roles (encoder), still attach empty per_role
        entry["benchmarks"] = per_role
        index.append(entry)

    return {"models": index}


def save_index(idx: Dict[str, Any]) -> None:
    os.makedirs(THIS_DIR, exist_ok=True)
    with open(INDEX_PATH, "w", encoding="utf-8") as f:
        json.dump(idx, f, ensure_ascii=False, indent=2)


def plot_role(role: str, role_results: Dict[str, Any]) -> Optional[str]:
    if plt is None:
        return None
    # Choose metric per role
    metric = None
    extractor = None
    if role == "mlm":
        metric = "top1_acc"
        extractor = lambda res: res.get("top1_acc")  # noqa: E731
    elif role.startswith("ner_"):
        metric = "strict_f1"
        extractor = lambda res: (res.get("strict") or {}).get("f1")  # noqa: E731
    elif role == "text_classification_cares":
        metric = "accuracy"
        extractor = lambda res: res.get("accuracy")  # noqa: E731
    elif role == "spacy":
        metric = "tokens_per_second"
        extractor = lambda res: res.get("tokens_per_second")  # noqa: E731
    else:
        return None

    # Gather data
    labels = []
    values = []
    for mid, res in role_results.items():
        if isinstance(res, dict) and "error" not in res:
            val = extractor(res) if extractor else None
            if val is not None:
                labels.append(mid)
                values.append(val)

    if not values:
        return None

    os.makedirs(FIG_DIR, exist_ok=True)
    fig_path = os.path.join(FIG_DIR, f"{role}.png")
    plt.figure(figsize=(max(8, len(labels) * 0.8), 4))
    bars = plt.bar(range(len(labels)), values, color="#4C78A8")
    plt.xticks(range(len(labels)), [l.split("/")[-1] for l in labels], rotation=45, ha="right")
    plt.ylabel(metric)
    plt.title(f"{role} — {metric}")
    # Annotate bars
    for b, v in zip(bars, values):
        plt.text(b.get_x() + b.get_width() / 2, b.get_height(), f"{v:.2f}", ha="center", va="bottom", fontsize=8)
    plt.tight_layout()
    plt.savefig(fig_path, dpi=160)
    plt.close()
    return fig_path


def build_graphs() -> List[str]:
    if plt is None:
        return []
    report = load_report()
    roles_results: Dict[str, Dict[str, Any]] = report.get("roles", {})
    out: List[str] = []
    for role, res in roles_results.items():
        p = plot_role(role, res)
        if p:
            out.append(p)
    return out


def main() -> None:
    idx = build_index()
    save_index(idx)
    print(f"Saved model index to: {INDEX_PATH}")
    paths = build_graphs()
    if paths:
        print("Generated figures:")
        for p in paths:
            print("-", p)
    else:
        print("No figures generated (matplotlib not available or no plottable data).")


if __name__ == "__main__":
    main()
