from src.pipeline.extraction_pipeline import ExtractionPipeline, ExtractionRequest


def test_packs_auto_detection_hta_dm_selected():
    pipeline = ExtractionPipeline()
    # Include many HTA/DM signals to exceed threshold
    text = (
        "SECCIÓN HIPERTENSIÓN: paciente con hipertensión arterial (HTA) y diabetes tipo 2 (DM2).\n"
        "LABORATORIO: HbA1c 7.5 %; glucosa 140 mg/dL; LDL 130 mg/dL; HDL 38 mg/dL; triglicéridos 200 mg/dL; colesterol total 230 mg/dL.\n"
        "MEDICAMENTOS: metformina 850 mg; losartán 50 mg; amlodipina 5 mg; atorvastatina 20 mg."
    )
    req = ExtractionRequest(patient_id="p_auto_htadm", doc_id="d_auto_htadm", text=text)
    resp = pipeline.run(req)

    v = resp.version
    packs = v.get("packs_loaded", [])
    disease_scores = v.get("disease_detection", {})
    assert "HTA_DM" in packs
    assert disease_scores.get("HTA_DM", 0) >= 0
