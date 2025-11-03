from src.temporal.temporal_engine import TemporalEngine


def test_extract_attribute_times_for_lab_sample_and_result():
    te = TemporalEngine()
    ctx = "Se tomó muestra el 01/02/2024 y el resultado fue el 03/02/2024. Glucosa 120 mg/dL."
    attrs = {"test_norm": "glucosa"}
    out = te.extract_attribute_times(attrs, ctx)
    # Expected to enrich with sample_time and result_time when cues present
    assert out.get("sample_time") == "2024-02-01"
    assert out.get("result_time") == "2024-02-03"


def test_extract_attribute_times_for_procedure_performed_on():
    te = TemporalEngine()
    ctx = "Se realizó la colecistectomía el 12/03/2023 sin complicaciones."
    attrs = {"procedure": "colecistectomía"}
    out = te.extract_attribute_times(attrs, ctx)
    assert out.get("performed_on") == "2023-03-12"
