#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Calibration harness: read benchmarks/report.json and emit suggested THRESHOLDS
for the extractor based on observed precision/recall/F1 for different roles.

Usage:
  python benchmarks/calibrate_thresholds.py

Output:
  - Prints suggested threshold updates
  - Writes a JSON proposal file: benchmarks/thresholds_proposal.json
"""
from __future__ import annotations

import json
import os
from typing import Any, Dict

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
REPORT_PATH = os.path.join(THIS_DIR, "report.json")
OUT_PATH = os.path.join(THIS_DIR, "thresholds_proposal.json")


def suggest_thresholds(report: Dict[str, Any]) -> Dict[str, Any]:
    """Heuristic suggestions using the benchmark report structure.

    - If a role shows high FP and zero TP (F1=0), raise min_score for that role (to be conservative)
    - If a role shows moderate F1 and balanced FP/FN, keep defaults
    - If a role shows strong F1, we can slightly lower thresholds to gain recall
    """
    proposals: Dict[str, Any] = {}

    roles = report.get("roles", {})

    # Medication Attributes
    medic_attr = roles.get("ner_medic_attr", {})
    medspaner_attr = medic_attr.get("medspaner/roberta-es-clinical-trials-medic-attr-ner", {})
    f1_attr = medspaner_attr.get("strict", {}).get("f1", 0.0)
    if f1_attr >= 0.8:
        proposals["med_attr_min_score"] = 0.7  # allow a bit more recall
    else:
        proposals["med_attr_min_score"] = 0.75

    # Temporal
    temporal = roles.get("ner_temporal", {})
    temporal_model = temporal.get("medspaner/roberta-es-clinical-trials-temporal-ner", {})
    f1_temp = temporal_model.get("strict", {}).get("f1", 0.0)
    if f1_temp < 0.4:
        proposals["temporal_min_score"] = 0.55  # be a bit stricter
    else:
        proposals["temporal_min_score"] = 0.5

    # CHEM models
    chem = roles.get("ner_pharmaconer", {})
    chem_any = [chem.get(k, {}) for k in chem.keys()]
    chem_f1s = [c.get("strict", {}).get("f1", 0.0) for c in chem_any]
    if all(x == 0.0 for x in chem_f1s):
        # Guard harder if CHEM is unreliable on our slices
        proposals["chem_min_score"] = 0.9
        proposals["chem_require_section"] = ["medicacion"]
        proposals["chem_require_catalog"] = True
    else:
        proposals["chem_min_score"] = 0.85

    # Neg/Spec looks good → keep/default
    # Agreement and relation bonuses: keep defaults

    # Speculation penalty: if many FN due to speculation (not visible here), tune later
    proposals.setdefault("speculation_penalty", 0.8)

    return proposals


def main() -> None:
    if not os.path.exists(REPORT_PATH):
        print(f"Report not found: {REPORT_PATH}")
        return
    with open(REPORT_PATH, "r", encoding="utf-8") as f:
        report = json.load(f)
    proposals = suggest_thresholds(report)
    print("Suggested threshold updates:\n", json.dumps(proposals, ensure_ascii=False, indent=2))
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(proposals, f, ensure_ascii=False, indent=2)
    print(f"Wrote: {OUT_PATH}")


if __name__ == "__main__":
    main()
