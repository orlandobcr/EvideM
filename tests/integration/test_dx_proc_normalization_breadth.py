from src.pipeline.extraction_pipeline import ExtractionPipeline, ExtractionRequest


def _mkreq(text: str) -> ExtractionRequest:
    return ExtractionRequest(patient_id="P1", doc_id="D1", text=text, sections={"_meta": {"auto_diseases": True}})


def test_common_dx_surface_variants_normalize():
    pipe = ExtractionPipeline()
    # Add EPOC and ACV variants alongside FA/IAM
    text = "Paciente con FA crónica. Antecedente de IAM en 2022. EPOC moderada estable. ACV previo sin secuelas."
    resp = pipe.run(_mkreq(text))
    conds = [e for e in resp.events if e.type == "condition"]
    assert conds, "No conditions extracted"
    has_icd_or_snomed = any(("icd10" in e.attributes) or ("snomed" in e.attributes) for e in conds)
    assert has_icd_or_snomed, f"Expected ICD-10 or SNOMED present in at least one condition. Got: {[e.attributes for e in conds]}"


def test_common_proc_surface_variants_normalize():
    pipe = ExtractionPipeline()
    # Laparoscopic cholecystectomy and coronary angioplasty variants
    text = "Se realizó colecistectomía laparoscópica en mayo de 2024. Programada angioplastia coronaria percutanea."
    resp = pipe.run(_mkreq(text))
    procs = [e for e in resp.events if e.type == "procedure"]
    assert procs, "No procedures extracted"
    assert any("snomed" in e.attributes for e in procs)


def test_tep_and_neumotorax_variants():
    pipe = ExtractionPipeline()
    text = "Sospecha de TEP vs neumotórax izquierdo."
    resp = pipe.run(_mkreq(text))
    conds = [e for e in resp.events if e.type == "condition"]
    assert conds, "No conditions extracted for TEP/neumotórax"
    assert any("snomed" in e.attributes for e in conds)


def test_stent_coronario_variants():
    pipe = ExtractionPipeline()
    text = "Se realizó angioplastia con stent coronario en 2023."
    resp = pipe.run(_mkreq(text))
    procs = [e for e in resp.events if e.type == "procedure"]
    assert procs, "No procedures extracted for stent"
    assert any("snomed" in e.attributes for e in procs)
