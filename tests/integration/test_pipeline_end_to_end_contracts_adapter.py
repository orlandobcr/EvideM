from datetime import date
from src.pipeline.extraction_pipeline import ExtractionPipeline, ExtractionRequest as PipeReq
from src.core.contracts import ExtractionRequest as ContractsReq


def test_end_to_end_via_contracts_adapter_meds_and_labs():
    pipe = ExtractionPipeline()
    text = (
        "Tratamiento: Metformina 850 mg VO cada 12 horas. "
        "Laboratorio: Glucosa 120 mg/dL."
    )
    creq = ContractsReq(
        patient_id="p_e2e",
        document_id="d_e2e",
        document_date=date.today(),
        document_type="nota_evolucion",
        text=text,
        metadata={}
    )
    preq = PipeReq.from_contracts(creq)
    resp = pipe.run(preq)
    assert resp and isinstance(resp.events, list)
    types = {e.type for e in resp.events}
    assert "medication" in types and "laboratory" in types
