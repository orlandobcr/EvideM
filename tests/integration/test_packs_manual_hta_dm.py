from src.pipeline.extraction_pipeline import ExtractionPipeline, ExtractionRequest


def test_packs_manual_forcing_hta_dm_in_version():
    pipeline = ExtractionPipeline()
    text = (
        "SECCIÓN DIABETES: Control metabólico.\n"
        "LABORATORIO: LDL 120 mg/dL; HDL 40 mg/dL; HbA1c 7.2 %."
    )
    req = ExtractionRequest(
        patient_id="p_htadm",
        doc_id="d_htadm",
        text=text,
        sections={"_meta": {"diseases": ["HTA_DM"], "auto_diseases": False}},
    )
    resp = pipeline.run(req)

    v = resp.version
    packs = v.get("packs_loaded", [])
    assert "core" in packs and "HTA_DM" in packs
    assert isinstance(resp.events, list)
