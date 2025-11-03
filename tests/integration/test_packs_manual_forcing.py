from src.pipeline.extraction_pipeline import ExtractionPipeline, ExtractionRequest


def test_packs_manual_forcing_vih_in_version():
    pipeline = ExtractionPipeline()
    text = (
        "LABORATORIO: CD4 350 cel/mm3; carga viral 2500 copias/ml.\n"
        "Impresión diagnóstica: paciente en seguimiento VIH."
    )
    req = ExtractionRequest(
        patient_id="p_vih",
        doc_id="d_vih",
        text=text,
        sections={"_meta": {"diseases": ["VIH"], "auto_diseases": False}},
    )
    resp = pipeline.run(req)

    v = resp.version
    assert isinstance(v, dict)
    packs = v.get("packs_loaded", [])
    # Forced packs should include VIH along with core
    assert "core" in packs and "VIH" in packs
    assert isinstance(resp.events, list)
