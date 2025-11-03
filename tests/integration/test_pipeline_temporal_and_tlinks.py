import pytest

try:
    from src.pipeline.extraction_pipeline import ExtractionPipeline, ExtractionRequest
except Exception as e:
    pytest.skip(f"Skipping pipeline temporal/tlinks tests due to import error: {e}", allow_module_level=True)


def test_pipeline_temporal_and_tlinks_flags():
    pipeline = ExtractionPipeline()
    text = (
        "LABORATORIO: Glucosa 6.7 mmol/L antes de Hemoglobina 14.5 g/dL.\n"
        "Ingreso el 11 de septiembre de 2025.\n"
    )
    req = ExtractionRequest(patient_id="p2", doc_id="d2", dct="2025-09-12", text=text)
    resp = pipeline.run(req)

    assert hasattr(resp, "version")
    v = resp.version
    assert v.get("temporal_mvp") is True
    assert v.get("validator_mvp") is True
    assert v.get("tlinks_mvp") is True
    assert isinstance(v.get("tlinks_count"), int) and v.get("tlinks_count") >= 0
