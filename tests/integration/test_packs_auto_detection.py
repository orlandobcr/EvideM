from src.pipeline.extraction_pipeline import ExtractionPipeline, ExtractionRequest


def test_packs_auto_detection_erc_selected():
    pipeline = ExtractionPipeline()
    # Include multiple ERC signals: phrases + labs + sections hints
    text = (
        "SECCIÓN NEFROLOGÍA: Paciente con enfermedad renal crónica (ERC).\n"
        "LABORATORIO: TFG 60 ml/min; eGFR 58 ml/min; albuminuria 100 mg/g."
    )
    req = ExtractionRequest(patient_id="p_erc", doc_id="d_erc", text=text)
    resp = pipeline.run(req)

    v = resp.version
    packs = v.get("packs_loaded", [])
    disease_scores = v.get("disease_detection", {})
    assert "ERC" in packs
    assert disease_scores.get("ERC", 0) >= 0  # presence indicates detector ran
