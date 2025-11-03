from src.pipeline.extraction_pipeline import ExtractionPipeline, ExtractionRequest


def test_condition_procedure_event_schema_and_attributes():
    pipe = ExtractionPipeline()
    text = (
        "Diagnósticos: hipertensión arterial y diabetes mellitus tipo 2. "
        "Se realizó colecistectomía el 12/03/2023."
    )
    req = ExtractionRequest(patient_id="pschema", doc_id="dschema", text=text)
    resp = pipe.run(req)

    events = resp.events or []
    conds = [e for e in events if e.type == "condition"]
    procs = [e for e in events if e.type == "procedure"]
    assert conds and procs

    c0 = conds[0]
    assert isinstance(c0.event_id, str) and c0.event_id
    assert isinstance(c0.confidence, float)
    assert isinstance(c0.evidence, dict) and isinstance(c0.evidence.get("context", ""), str)
    ca = c0.attributes
    assert ca.get("dx_norm") and (ca.get("icd10") or ca.get("snomed"))

    p0 = procs[0]
    assert isinstance(p0.event_id, str) and p0.event_id
    assert isinstance(p0.confidence, float)
    assert isinstance(p0.evidence, dict) and isinstance(p0.evidence.get("context", ""), str)
    pa = p0.attributes
    assert pa.get("proc_norm") and pa.get("snomed")
    assert isinstance(pa.get("performed_on"), str) and len(pa.get("performed_on")) == 10  # ISO date YYYY-MM-DD
