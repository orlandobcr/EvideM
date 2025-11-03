from datetime import date
from src.temporal.temporal_engine import TemporalEngine
from src.core.entities import TemporalGranularity


def test_temporal_month_year_granularity():
    te = TemporalEngine()
    txt = "Control en sep de 2025 por consulta programada."
    ti = te.attach_temporal({}, txt)
    assert ti is not None
    assert ti.value == date(2025, 9, 1)
    assert ti.granularity == TemporalGranularity.MONTH


def test_temporal_year_only_granularity():
    te = TemporalEngine()
    txt = "Seguimiento previsto en 2025 por cronograma anual."
    ti = te.attach_temporal({}, txt)
    assert ti is not None
    assert ti.value == date(2025, 1, 1)
    assert ti.granularity == TemporalGranularity.YEAR
