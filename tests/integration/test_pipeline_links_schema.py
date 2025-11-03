from src.pipeline.extraction_pipeline import ExtractionPipeline, ExtractionRequest


def test_pipeline_links_schema_and_presence():
    pipeline = ExtractionPipeline()
    # Single sentence with two lab results and BEFORE cue
    text = "LABORATORIO: Glucosa 6.7 mmol/L antes de Hemoglobina 14.5 g/dL."
    req = ExtractionRequest(patient_id="p4", doc_id="d4", text=text)
    resp = pipeline.run(req)

    assert hasattr(resp, "links")
    assert isinstance(resp.links, list)
    # Validate schema of links if any present
    if len(resp.links) > 0:
        l0 = resp.links[0]
        assert set(["rel", "source_event_id", "target_event_id", "confidence", "evidence"]).issubset(l0.keys())
    # Version flags remain present
    assert resp.version.get("tlinks_mvp") is True
    assert isinstance(resp.version.get("tlinks_count"), int)
