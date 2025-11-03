from src.temporal.temporal_engine import TemporalEngine


def test_attribute_times_only_result_present_sets_result_time():
    te = TemporalEngine()
    ctx = "Resultado informado el 15/04/2024. Glucosa 100 mg/dL."
    out = te.extract_attribute_times({"test_norm": "glucosa"}, ctx)
    # Expect only result_time to be set and as ISO string
    assert out.get("result_time") in ("2024-04-15",)


def test_attribute_times_literal_month_for_procedure():
    te = TemporalEngine()
    ctx = "Se realizó cirugía en marzo de 2024 sin incidencias."
    out = te.extract_attribute_times({"procedure": "cirugía"}, ctx)
    # Month-year granularity: choose first-of-month for performed_on
    assert out.get("performed_on") in ("2024-03-01",)
