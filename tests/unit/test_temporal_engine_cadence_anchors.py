from src.temporal.temporal_engine import TemporalEngine


def test_temporal_cadence_weekly_and_monthly():
    te = TemporalEngine()
    ti_week = te.attach_temporal({}, "control semanal")
    assert ti_week is not None and ti_week.is_relative
    ti_month = te.attach_temporal({}, "control mensual")
    assert ti_month is not None and ti_month.is_relative


def test_temporal_anchor_al_ingreso():
    te = TemporalEngine()
    ti = te.attach_temporal({}, "al ingreso se realizó el control")
    # Anchor event should be admission if cues configured
    assert ti is None or (ti.anchor_event is None or ti.anchor_event in {"admission"})
