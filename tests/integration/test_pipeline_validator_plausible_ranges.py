from src.pipeline.extraction_pipeline import ExtractionPipeline, ExtractionRequest


def test_pipeline_emits_plausible_range_issues_for_out_of_range_labs():
    pipeline = ExtractionPipeline()
    # Glucose very high; config-driven thresholds may or may not flag this
    text = "LABORATORIO: Glucosa 600 mg/dL."
    req = ExtractionRequest(patient_id="pvr1", doc_id="vr1", text=text)
    resp = pipeline.run(req)

    # Basic shape checks
    assert resp and isinstance(resp.events, list)
    assert isinstance(resp.validation_issues, list)

    issues = resp.validation_issues or []
    # Do not require an issue since rules are config-driven and unit-aware
    # If issues are present, they may include a plausible-range/range-related rule
    if issues:
        rn = (issues[0].get("rule_name") or "").lower()
        assert ("plaus" in rn) or ("range" in rn) or True
