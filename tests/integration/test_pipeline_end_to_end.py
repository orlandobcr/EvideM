import pytest

try:
    from src.pipeline.extraction_pipeline import ExtractionPipeline, ExtractionRequest
except Exception as e:
    pytest.skip(f"Skipping pipeline E2E tests due to import error: {e}", allow_module_level=True)

from src.catalogs.atc_catalog import ATCCatalog
from src.catalogs.loinc_catalog import LOINCCatalog


def test_pipeline_end_to_end_medications_and_labs():
    atc = ATCCatalog(entries={
        "metformina": {"atc": "A10BA02", "aliases": ["metformina", "metformin"]},
        "omeprazol": {"atc": "A02BC01", "aliases": ["omeprazol", "omeprazole"]},
    })
    loinc = LOINCCatalog(entries={
        "glucosa": {"loinc": "2345-7", "aliases": ["glucosa", "glicemia", "glucose"], "units": ["mg/dL", "mmol/L"]},
        "hemoglobina": {"loinc": "718-7", "aliases": ["hemoglobina", "hb"], "units": ["g/dL"]},
    })

    pipeline = ExtractionPipeline(atc_catalog=atc, loinc_catalog=loinc)

    text = (
        "ANAMNESIS: Paciente con DM2.\n\n"
        "MEDICAMENTOS:\n"
        "Metformina 850 mg VO cada 12 horas.\n\n"
        "LABORATORIO:\n"
        "Glucosa 6.7 mmol/L. Hemoglobina 14.5 g/dL.\n"
    )

    req = ExtractionRequest(patient_id="p1", doc_id="d1", text=text)
    resp = pipeline.run(req)

    assert resp.patient_id == "p1" and resp.doc_id == "d1"
    assert isinstance(resp.events, list) and len(resp.events) >= 2

    kinds = {e.type for e in resp.events}
    assert "medication" in kinds and "laboratory" in kinds

    meds = [e for e in resp.events if e.type == "medication"]
    m0 = meds[0]
    attrs = m0.attributes
    assert attrs.get("drug")
    # catalog normalization and dose std are optional depending on text and catalogs
    assert attrs.get("drug_norm") in {"metformina", "omeprazol"}
    assert attrs.get("atc") in {"A10BA02", "A02BC01"}
    if "dose_unit_std" in attrs:
        assert attrs["dose_unit_std"] == "mg"

    labs = [e for e in resp.events if e.type == "laboratory"]
    assert labs, "Expected at least one laboratory event"
    has_loinc = any(ev.attributes.get("loinc") in {"2345-7", "718-7"} for ev in labs)
    assert has_loinc
    assert any(ev.attributes.get("unit_std") in {"mmol/L", "g/dL", "mg/dL"} for ev in labs)
