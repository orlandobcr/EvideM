from src.pipeline.extraction_pipeline import ExtractionPipeline, ExtractionRequest


def test_duplicate_lab_result_validator_triggers_on_same_loinc_same_result_time():
    pipe = ExtractionPipeline()
    text = (
        "Laboratorio: resultado el 03/02/2024. Glucosa 120 mg/dL. "
        "Laboratorio: resultado el 03/02/2024. Glucosa 118 mg/dL."
    )
    req = ExtractionRequest(patient_id="pdup", doc_id="ddup", text=text)
    resp = pipe.run(req)

    issues = resp.validation_issues or []
    # Expect at least one duplicate-related issue when rule is enabled via validators.json
    assert any("duplicate" in (i.get("rule_name") or "").lower() for i in issues)


def test_lab_sample_before_result_uses_attribute_times():
    pipe = ExtractionPipeline()
    # Intentionally inverted: result earlier than sample to trigger ordering warning
    text = (
        "Laboratorio: resultado el 03/02/2024. Muestra tomada el 05/02/2024. Glucosa 100 mg/dL."
    )
    req = ExtractionRequest(patient_id="pord", doc_id="dord", text=text)
    resp = pipe.run(req)

    issues = resp.validation_issues or []
    # Expect ordering rule to warn when sample_time > result_time
    assert any("sample" in (i.get("rule_name") or "").lower() or "order" in (i.get("rule_name") or "").lower() for i in issues)
