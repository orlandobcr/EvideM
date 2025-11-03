from src.pipeline.extraction_pipeline import ExtractionPipeline, ExtractionRequest


def test_pipeline_emits_condition_and_procedure_events_with_normalization_and_times():
    pipe = ExtractionPipeline()
    text = (
        "Diagnósticos: hipertensión arterial y diabetes mellitus tipo 2. "
        "Se realizó colecistectomía el 12/03/2023."
    )
    req = ExtractionRequest(patient_id="p1", doc_id="d1", text=text)
    resp = pipe.run(req)

    assert resp and isinstance(resp.events, list)

    # Find condition and procedure events
    conds = [e for e in resp.events if e.type == "condition"]
    procs = [e for e in resp.events if e.type == "procedure"]
    assert len(conds) >= 1
    assert len(procs) >= 1

    # Condition normalization present (dx_norm + at least one code)
    c0 = conds[0]
    attrs_c = c0.attributes
    assert attrs_c.get("dx_norm")
    assert attrs_c.get("icd10") or attrs_c.get("snomed")

    # Procedure normalization present and performed_on time
    p0 = procs[0]
    attrs_p = p0.attributes
    assert attrs_p.get("proc_norm")
    assert attrs_p.get("snomed")
    # Per-attribute time attached for procedures (performed_on)
    assert attrs_p.get("performed_on") == "2023-03-12"
