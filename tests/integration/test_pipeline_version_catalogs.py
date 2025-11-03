from src.pipeline.extraction_pipeline import ExtractionPipeline, ExtractionRequest


def test_pipeline_version_catalogs_metadata_structure():
    pipe = ExtractionPipeline()
    req = ExtractionRequest(patient_id="pvc1", doc_id="dvc1", text="Paciente con HTA y DM2. Glucosa 120 mg/dL.")
    resp = pipe.run(req)

    version = resp.version or {}
    catalogs = version.get("catalogs")
    assert isinstance(catalogs, dict) and len(catalogs) >= 1

    # Normalize keys for robust matching
    keys_lower = {k.lower(): k for k in catalogs.keys()}
    # Expect at least two of the known catalogs to be present
    expected_any = ["atc", "loinc", "icd", "snomed"]
    present = [ek for ek in expected_any if any(ek in k for k in keys_lower.keys())]
    assert len(present) >= 2, f"Expected at least two known catalogs, got keys: {list(catalogs.keys())}"

    # Each catalog entry should be a dict with at least a 'count'
    for meta in catalogs.values():
        assert isinstance(meta, dict)
        assert "count" in meta and isinstance(meta["count"], int)
        # Optional fields checks
        if "hash" in meta:
            assert isinstance(meta["hash"], str) and len(meta["hash"]) > 0
        # alias_collisions should always be present (may be empty)
        assert "alias_collisions" in meta and isinstance(meta["alias_collisions"], list)
