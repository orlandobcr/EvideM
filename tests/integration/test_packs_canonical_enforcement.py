from src.pipeline.extraction_pipeline import ExtractionPipeline, ExtractionRequest


def test_packs_force_non_canonical_is_rejected_when_canonical_required():
    pipe = ExtractionPipeline()
    # Force non-canonical disease code (CKD) with auto detection off
    text = "Paciente con enfermedad renal crónica en control metabólico."
    req = ExtractionRequest(
        patient_id="pcanon1",
        doc_id="dcanon1",
        text=text,
        sections={"_meta": {"diseases": ["CKD"], "auto_diseases": False}},
    )
    resp = pipe.run(req)
    packs = (resp.version or {}).get("packs_loaded", [])
    assert isinstance(packs, list)
    # Only 'core' expected; non-canonical 'CKD' should not be accepted
    assert "core" in packs
    assert not any(p == "CKD" for p in packs)


def test_packs_force_canonical_is_accepted():
    pipe = ExtractionPipeline()
    text = "Paciente con ERC en seguimiento."
    req = ExtractionRequest(
        patient_id="pcanon2",
        doc_id="dcanon2",
        text=text,
        sections={"_meta": {"diseases": ["ERC"], "auto_diseases": False}},
    )
    resp = pipe.run(req)
    packs = (resp.version or {}).get("packs_loaded", [])
    assert "core" in packs and "ERC" in packs
