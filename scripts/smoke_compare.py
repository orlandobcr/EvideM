#!/usr/bin/env python3
"""
Compare CHEM vs no-chem smoke outputs for a folder of .txt notes.

It runs the batch extraction twice (chem and no-chem) and produces a comparison
JSON and optional CSV summarizing:
- candidates count and average confidence
- count of normalized drugs (ATC present)
- attribute coverage (dose, route, frequency)
- evidence engine counts

Usage:
  PYTHONPATH=./ MODEL_DEVICE=cpu python scripts/smoke_compare.py \
    --input ./smoke_notes --output_base ./smoke_cmp [--csv]
"""
from __future__ import annotations

import argparse
import csv
import json
import os
from pathlib import Path
from typing import Any, Dict, List

from scripts.batch_extract import run_extraction


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def metricize_note(json_list: List[Dict[str, Any]]) -> Dict[str, Any]:
    num = len(json_list)
    avg_conf = sum(d.get("confidence", 0.0) for d in json_list) / num if num else 0.0
    num_atc = sum(1 for d in json_list if d.get("attributes", {}).get("atc"))
    num_dose = sum(1 for d in json_list if d.get("attributes", {}).get("dose_value"))
    num_route = sum(1 for d in json_list if d.get("attributes", {}).get("route"))
    num_freq = sum(1 for d in json_list if d.get("attributes", {}).get("frequency_value"))
    # evidence engines
    engines: Dict[str, int] = {}
    for d in json_list:
        for src in d.get("evidence", {}).get("sources", []):
            eng = src.get("engine", "?")
            engines[eng] = engines.get(eng, 0) + 1
    return {
        "num_candidates": num,
        "avg_confidence": round(avg_conf, 4),
        "num_with_atc": num_atc,
        "num_with_dose": num_dose,
        "num_with_route": num_route,
        "num_with_frequency": num_freq,
        "evidence_counts": engines,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--output_base", required=True)
    ap.add_argument("--csv", action="store_true")
    args = ap.parse_args()

    os.environ.setdefault("MODEL_DEVICE", "cpu")
    input_dir = Path(args.input)
    out_base = Path(args.output_base)
    out_chem = out_base / "chem"
    out_no = out_base / "no_chem"

    out_base.mkdir(parents=True, exist_ok=True)

    # Run both modes
    run_extraction(input_dir, out_chem, use_chem=True)
    run_extraction(input_dir, out_no, use_chem=False)

    # Compare per-note
    rows: List[Dict[str, Any]] = []
    for txt_path in sorted(input_dir.glob("*.txt")):
        stem = txt_path.stem
        chem_file = out_chem / f"{stem}.json"
        no_file = out_no / f"{stem}.json"
        chem_list = load_json(chem_file) if chem_file.exists() else []
        no_list = load_json(no_file) if no_file.exists() else []
        chem_m = metricize_note(chem_list)
        no_m = metricize_note(no_list)
        rows.append({
            "file": f"{stem}.txt",
            "chem": chem_m,
            "no_chem": no_m,
        })

    # Write comparison JSON
    (out_base / "comparison.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")

    # Optional CSV with top-line metrics
    if args.csv:
        with (out_base / "comparison.csv").open("w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow([
                "file",
                "chem_num", "no_num",
                "chem_avg_conf", "no_avg_conf",
                "chem_atc", "no_atc",
                "chem_dose", "no_dose",
                "chem_route", "no_route",
                "chem_freq", "no_freq",
            ])
            for r in rows:
                c = r["chem"]; n = r["no_chem"]
                writer.writerow([
                    r["file"],
                    c["num_candidates"], n["num_candidates"],
                    c["avg_confidence"], n["avg_confidence"],
                    c["num_with_atc"], n["num_with_atc"],
                    c["num_with_dose"], n["num_with_dose"],
                    c["num_with_route"], n["num_with_route"],
                    c["num_with_frequency"], n["num_with_frequency"],
                ])

    print(json.dumps({"wrote": str(out_base)}, ensure_ascii=False))


if __name__ == "__main__":
    main()


