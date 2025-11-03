#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path

from src.pipeline.extraction_pipeline import ExtractionPipeline, ExtractionRequest


def main():
    text = (
        "ANAMNESIS: Paciente con HTA y DM2.\n"
        "MEDICAMENTOS: Metformina 850 mg VO cada 12 horas.\n"
        "LABORATORIO: Glucosa 6.7 mmol/L. Hemoglobina 14.5 g/dL.\n"
        "PROCEDIMIENTOS: Se realizó colecistectomía en marzo de 2023.\n"
    )
    pipe = ExtractionPipeline()
    req = ExtractionRequest(patient_id="demo-p", doc_id="demo-d", text=text)
    resp = pipe.run(req)
    print("== Demo Summary ==")
    print(f"patient: {resp.patient_id} doc: {resp.doc_id} events: {len(resp.events)} issues: {len(resp.validation_issues)}")
    for e in resp.events:
        if e.type in ("medication", "laboratory", "procedure", "condition"):
            print(json.dumps({
                "id": e.event_id,
                "type": e.type,
                "attrs": e.attributes,
                "confidence": e.confidence,
            }, ensure_ascii=False))
    print("== Version ==")
    print(json.dumps(resp.version, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
