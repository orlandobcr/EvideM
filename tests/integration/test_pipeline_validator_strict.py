from src.pipeline.extraction_pipeline import ExtractionPipeline, ExtractionRequest


def test_duplicate_lab_result_strict_rule_and_severity():
    pipe = ExtractionPipeline()
    text = (
        "Laboratorio: resultado el 03/02/2024. Glucosa 120 mg/dL. "
        "Laboratorio: resultado el 03/02/2024. Glucosa 118 mg/dL."
    )
    req = ExtractionRequest(patient_id="pdup2", doc_id="ddup2", text=text)
    resp = pipe.run(req)

    issues = resp.validation_issues or []
    # Must contain duplicate_lab_result with informational severity
    hits = [i for i in issues if (i.get("rule_name") == "duplicate_lab_result")]
    assert hits, f"No duplicate_lab_result issue found. Issues: {issues}"
    assert all((h.get("severity") in ("info", "warning")) for h in hits)


def test_lab_sample_before_result_strict_rule_and_severity():
    pipe = ExtractionPipeline()
    text = (
        "Laboratorio: resultado el 03/02/2024. Muestra tomada el 05/02/2024. Glucosa 100 mg/dL."
    )
    req = ExtractionRequest(patient_id="pord2", doc_id="dord2", text=text)
    resp = pipe.run(req)

    issues = resp.validation_issues or []
    hits = [i for i in issues if (i.get("rule_name") == "lab_sample_before_result")]
    assert hits, f"No lab_sample_before_result issue found. Issues: {issues}"
    # Expect a warning-level issue for ordering problems
    assert any(h.get("severity") == "warning" for h in hits)
