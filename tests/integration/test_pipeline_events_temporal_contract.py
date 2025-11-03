from src.pipeline.extraction_pipeline import ExtractionPipeline, ExtractionRequest


def test_events_include_temporal_structure_value_or_period():
    pipe = ExtractionPipeline()
    text = (
        "Ingreso el 01/02/2024. Diagnósticos: hipertensión arterial. "
        "Se tomó muestra el 02/02/2024 y el resultado fue el 03/02/2024. Glucosa 120 mg/dL."
    )
    req = ExtractionRequest(patient_id="ptemp1", doc_id="dtemp1", text=text)
    resp = pipe.run(req)
    assert resp and isinstance(resp.events, list)
    # At least one event should have temporal structure available
    has_temporal = any((getattr(e, "temporal", None) is not None) or ("temporal" in getattr(e, "attributes", {})) for e in resp.events)
    assert has_temporal, "Expected events to include temporal structure (value or period), but none found"
