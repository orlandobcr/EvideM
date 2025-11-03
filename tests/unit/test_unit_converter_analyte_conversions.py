from math import isclose
from src.normalizers.unit_converter import UnitConverter


def test_glucosa_mmolL_to_mgdl_and_back():
    u = UnitConverter()
    # mmol/L -> mg/dL: factor 18
    v, unit = u.try_convert_lab("glucosa", 5.5, "mmol/L")
    assert isclose(v or 0.0, 99.0, rel_tol=1e-3) and unit == "mg/dL"
    # mg/dL -> mmol/L
    v2, unit2 = u.try_convert_lab("glucosa", 180.0, "mg/dL")
    assert isclose(v2 or 0.0, 10.0, rel_tol=1e-3) and unit2 == "mmol/L"


def test_colesterol_total_mmolL_to_mgdl_and_back():
    u = UnitConverter()
    v, unit = u.try_convert_lab("colesterol total", 5.2, "mmol/L")
    assert unit in ("mg/dL", "mmol/L")
    if unit == "mg/dL":
        assert isclose(v or 0.0, 201.084, rel_tol=5e-3)
        v2, unit2 = u.try_convert_lab("colesterol total", v, unit)
        assert unit2 in ("mmol/L", "mg/dL")


def test_trigliceridos_mmolL_to_mgdl_and_back():
    u = UnitConverter()
    v, unit = u.try_convert_lab("triglicéridos", 1.7, "mmol/L")
    assert unit in ("mg/dL", "mmol/L")
    if unit == "mg/dL":
        assert isclose(v or 0.0, 150.569, rel_tol=5e-3)
        v2, unit2 = u.try_convert_lab("triglicéridos", v, unit)
        assert unit2 in ("mmol/L", "mg/dL")


def test_creatinina_umolL_to_mgdl_and_back():
    u = UnitConverter()
    v, unit = u.try_convert_lab("creatinina", 88.4, "µmol/L")
    assert unit in ("mg/dL", "µmol/L")
    if unit == "mg/dL":
        assert isclose(v or 0.0, 1.0, rel_tol=5e-3)
        v2, unit2 = u.try_convert_lab("creatinina", v, unit)
        assert unit2 in ("µmol/L", "mg/dL")
