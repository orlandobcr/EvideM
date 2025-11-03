from datetime import date
from src.pipeline.extraction_pipeline import ExtractionPipeline, ExtractionRequest as PipeReq
from src.core.contracts import ExtractionRequest as ContractsReq


def test_pipeline_accepts_core_contracts_request_via_adapter():
    pipe = ExtractionPipeline()
    # Build a core/contracts request
    creq = ContractsReq(
        patient_id="pctr1",
        document_id="dctr1",
        document_date=date.today(),
        document_type="nota_evolucion",
        text="Diagnósticos: hipertensión arterial. Glucosa 120 mg/dL.",
        metadata={"diseases": ["HTA"], "auto_diseases": True},
    )
    preq = PipeReq.from_contracts(creq)
    resp = pipe.run(preq)
    assert resp and isinstance(resp.events, list) and len(resp.events) >= 1
    # Ensure packs_loaded keys are present and response structure is intact
    assert "packs_loaded" in resp.version
