#!/usr/bin/env python3
"""
Process a folder of .txt clinical notes and dump JSON extractions for inspection.

Pipeline:
- Preprocess text (sections, cleaning)
- Hybrid extraction (regex anchored + NLP attributes, neg/spec filtering, optional CHEM with catalog)

Usage:
  MODEL_DEVICE=cpu python scripts/batch_extract.py --input ./notes --output ./out_json [--chem]
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any, Dict, List

from src.extractors.preprocessor import ClinicalPreprocessor
from src.extractors.hybrid_extractor import HybridExtractor
from src.catalogs.atc_catalog import ATCCatalog


def load_demo_atc_catalog() -> ATCCatalog:
    # Minimal ATC catalog for smoke runs; extend with real data as needed
    return ATCCatalog(
        entries={
            "metformina": {"atc": "A10BA02", "aliases": ["metformina", "metformin"]},
            "omeprazol": {"atc": "A02BC01", "aliases": ["omeprazol", "omeprazole"]},
            "aspirina": {"atc": "B01AC06", "aliases": ["aspirina", "ácido acetilsalicílico", "asa"]},
        }
    )


def run_extraction(input_dir: Path, output_dir: Path, use_chem: bool) -> List[Dict[str, Any]]:
    output_dir.mkdir(parents=True, exist_ok=True)
    preproc = ClinicalPreprocessor()
    catalog = load_demo_atc_catalog() if use_chem else None
    extractor = HybridExtractor(atc_catalog=catalog)

    results_index: List[Dict[str, Any]] = []

    for txt_path in sorted(input_dir.glob("*.txt")):
        text = txt_path.read_text(encoding="utf-8")
        processed = preproc.process(text)
        sections = processed.get("sections", {})

        # Derive section type if we see a medication section
        section_type = None
        for sec in sections.values():
            if getattr(sec, "type", "") == "medicacion":
                section_type = "medicacion"
                break

        candidates = extractor.extract_medications(
            processed.get("cleaned_text", text),
            section_type=section_type,
        )

        # Serialize candidates
        out = [
            {
                "kind": c.kind,
                "span": list(c.span),
                "text": c.text,
                "attributes": c.attributes,
                "confidence": c.confidence,
                "evidence": c.evidence,
            }
            for c in candidates
        ]

        out_file = output_dir / f"{txt_path.stem}.json"
        out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

        results_index.append({
            "file": str(txt_path.name),
            "num_candidates": len(out),
            "avg_confidence": (sum(c["confidence"] for c in out) / max(1, len(out))) if out else 0.0,
        })

    # Write an index summary
    (output_dir / "_index.json").write_text(json.dumps(results_index, ensure_ascii=False, indent=2), encoding="utf-8")
    return results_index


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="Folder with .txt files")
    parser.add_argument("--output", required=True, help="Folder to dump JSON outputs")
    parser.add_argument("--chem", action="store_true", help="Enable CHEM catalog-gated extraction bonus")
    parser.add_argument("--emit-sections", action="store_true", help="Emit sections summary into a meta JSON file")
    parser.add_argument("--emit-temporal", action="store_true", help="Emit temporal map into a meta JSON file")
    args = parser.parse_args()

    input_dir = Path(args.input)
    output_dir = Path(args.output)
    if not input_dir.exists():
        raise SystemExit(f"Input folder not found: {input_dir}")

    os.environ.setdefault("MODEL_DEVICE", "cpu")
    index = run_extraction(input_dir, output_dir, use_chem=args.chem)
    # Optional meta emission per file
    if args.emit_sections or args.emit_temporal:
        # lightweight in-process re-use
        from src.extractors.nlp_engine import ClinicalNLPEngine
        preproc = ClinicalPreprocessor()
        nlp = ClinicalNLPEngine()
        for txt_path in sorted(input_dir.glob("*.txt")):
            text = txt_path.read_text(encoding="utf-8")
            processed = preproc.process(text)
            meta: Dict[str, Any] = {"file": txt_path.name}
            if args.emit_sections:
                meta["sections"] = [getattr(s, "type", "") for s in processed.get("sections", {}).values()]
            if args.emit_temporal:
                tmap = nlp.map_temporal(nlp.extract_temporal_spans(processed.get("cleaned_text", text)))
                meta["temporal_map"] = tmap
            (output_dir / f"{txt_path.stem}__meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(index, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()


