from src.normalizers.unit_converter import UnitConverter


def test_glucose_mmolL_to_mgdl_and_back_close():
    uc = UnitConverter()
    v, u = uc.try_convert_lab("glucosa", 5.5, "mmol/L")
    assert u == "mg/dL"
    assert abs(v - 99.0) < 0.6  # allow small tolerance
    v2, u2 = uc.try_convert_lab("glucosa", v, u)
    assert u2 == "mmol/L"
    assert abs(v2 - 5.5) < 0.05


essentials = [
    ("sodio", 140, "mmol/L"),
    ("potasio", 4.0, "mmol/L"),
]

def test_electrolytes_identity_mmoleq():
    uc = UnitConverter()
    for analyte, val, unit in essentials:
        v, u = uc.try_convert_lab(analyte, val, unit)
        # identity (mmol/L stays canonical mmol/L, mEq/L maps to mmol/L)
        assert u in ("mmol/L", "mEq/L")


def test_thyroid_psa_crp_identity():
    uc = UnitConverter()
    v, u = uc.try_convert_lab("tsh", 2.4, "mIU/L")
    assert u == "mIU/L"
    v, u = uc.try_convert_lab("psa", 3.1, "ng/mL")
    assert u == "ng/mL"
    v, u = uc.try_convert_lab("proteína c reactiva", 10, "mg/L")
    assert u == "mg/L"


def test_lipids_mmolL_to_mgdl():
    uc = UnitConverter()
    for analyte in ("colesterol total", "hdl colesterol", "ldl colesterol"):
        v, u = uc.try_convert_lab(analyte, 1.0, "mmol/L")
        assert u == "mg/dL"
        assert 38.0 < v < 39.5
