#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from src.pipeline.extraction_pipeline import ExtractionPipeline, ExtractionRequest
from src.catalogs.atc_catalog import ATCCatalog
from src.catalogs.loinc_catalog import LOINCCatalog
from src.temporal.temporal_engine import TemporalEngine
from src.validators.clinical_validator import ClinicalValidator


def load_catalog(path: str) -> dict:
    if not path:
        return {}
    if not os.path.exists(path):
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def main() -> None:
    ap = argparse.ArgumentParser(description="Batch extract clinical evidence from a folder of notes")
    ap.add_argument("--input", required=True, help="Input folder with .txt notes")
    ap.add_argument("--output", required=True, help="Output folder for JSON results")
    ap.add_argument("--atc", default="", help="Path to ATC catalog JSON (optional)")
    ap.add_argument("--loinc", default="", help="Path to LOINC catalog JSON (optional)")
    ap.add_argument("--no-temporal", action="store_true", help="Disable temporal extraction")
    ap.add_argument("--no-validator", action="store_true", help="Disable clinical validator")
    ap.add_argument("--no-tlinks", action="store_true", help="Disable TLINK inference")
    ap.add_argument("--summary", action="store_true", help="Print a short summary per file")
    ap.add_argument("--demo", action="store_true", help="Run with bundled demo catalogs and minimal output for quick smoke")
    ap.add_argument("--diseases", default="", help="Comma-separated disease packs to force (e.g., VIH,ERC)")
    ap.add_argument("--no-auto-diseases", action="store_true", help="Disable auto disease detection")
    ap.add_argument("--max-disease-packs", type=int, default=2, help="Max number of auto-detected disease packs")
    args = ap.parse_args()

    inp = Path(args.input)
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)

    # Default seed paths
    base = Path(__file__).resolve().parent.parent
    default_atc = base / "catalogs" / "data" / "atc.json"
    default_loinc = base / "catalogs" / "data" / "loinc.json"

    atc_entries = load_catalog(args.atc) if args.atc else (json.loads(default_atc.read_text(encoding="utf-8")) if default_atc.exists() else {})
    loinc_entries = load_catalog(args.loinc) if args.loinc else (json.loads(default_loinc.read_text(encoding="utf-8")) if default_loinc.exists() else {})

    atc = ATCCatalog(atc_entries) if atc_entries else None
    loinc = LOINCCatalog(loinc_entries) if loinc_entries else None

    pipeline = ExtractionPipeline(
        atc_catalog=atc,
        loinc_catalog=loinc,
        temporal_engine=(None if args.no_temporal else TemporalEngine()),
        validator=(ClinicalValidator({}) if args.no_validator else None),
    )
    if args.demo:
        print("Running in DEMO mode with bundled catalogs")

    txt_files = sorted([p for p in inp.glob("*.txt")])
    total_events = 0
    meds = labs = 0
    norm_atc = norm_loinc = 0
    v_issues = tlinks = 0
    for tf in txt_files:
        text = tf.read_text(encoding="utf-8")
        req = ExtractionRequest(patient_id="UNKNOWN", doc_id=tf.stem, text=text)
        # attach meta for disease pack selection
        meta = {}
        if args.diseases:
            meta["diseases"] = [d.strip() for d in args.diseases.split(",") if d.strip()]
        meta["auto_diseases"] = not args.no_auto_diseases
        meta["max_disease_packs"] = args.max_disease_packs
        # monkey patch .model_dump to include meta
        # Not changing the pydantic model for brevity; pass meta via request.sections
        req.sections = {"_meta": meta}
        resp = pipeline.run(req)
        if args.no_tlinks:
            resp.links = []
        # Attach simple catalog/version info in summary
        if args.summary:
            ver = resp.version or {}
            ver.setdefault("catalogs", {})
            ver["catalogs"].setdefault("loinc_version", "seed-json")
            ver["catalogs"].setdefault("atc_version", "seed-json")
        payload = json.dumps(resp.model_dump(), ensure_ascii=False, indent=2)
        (out / f"{tf.stem}.json").write_text(payload, encoding="utf-8")
        print(f"Wrote {out / f'{tf.stem}.json'}")

        # stats
        total_events += len(resp.events)
        v_issues += len(resp.validation_issues)
        tlinks += len(resp.links)
        for e in resp.events:
            if e.type == "medication":
                meds += 1
                attrs = e.attributes
                if attrs.get("atc"):
                    norm_atc += 1
            elif e.type == "laboratory":
                labs += 1
                attrs = e.attributes
                if attrs.get("loinc"):
                    norm_loinc += 1

    if args.summary and txt_files:
        print("\n=== Summary ===")
        print(f"Files: {len(txt_files)} | Events: {total_events}")
        print(f"Meds: {meds} (ATC normalized: {norm_atc}) | Labs: {labs} (LOINC normalized: {norm_loinc})")
        print(f"TLINKs: {tlinks} | Validation issues: {v_issues}")


if __name__ == "__main__":
    main()
