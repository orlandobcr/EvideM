from src.pipeline.extraction_pipeline import ExtractionPipeline, ExtractionRequest


def test_pipeline_emits_dose_sanity_warnings_for_high_dose():
    pipeline = ExtractionPipeline()
    # Ibuprofeno max mg per validators.json is 800; use 1200 mg to trigger warning
    text = "MEDICAMENTOS: Ibuprofeno 1200 mg VO."
    req = ExtractionRequest(patient_id="pv", doc_id="dose1", text=text)
    resp = pipeline.run(req)

    assert isinstance(resp.validation_issues, list)
    has_ds = any(iss.get("rule_name") == "dose_sanity" for iss in resp.validation_issues)
    assert has_ds, f"Expected dose_sanity issue, got: {resp.validation_issues}"
