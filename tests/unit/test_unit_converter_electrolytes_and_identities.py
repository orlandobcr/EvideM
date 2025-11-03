from math import isclose
from src.normalizers.unit_converter import UnitConverter


def test_electrolytes_mmolL_meqL_identity():
    u = UnitConverter()
    # Sodium/potassium 1:1 mmol/L <-> mEq/L (clinical simplification)
    v_na, u_na = u.try_convert_lab("sodio", 140.0, "mmol/L")
    assert isclose(v_na or 0.0, 140.0, rel_tol=1e-6) and (u_na or "").lower() in {"mmol/l", "meq/l"}
    v_k, u_k = u.try_convert_lab("potasio", 4.2, "mEq/L")
    assert isclose(v_k or 0.0, 4.2, rel_tol=1e-6) and (u_k or "").lower() in {"mmol/l", "meq/l"}


def test_identity_mappings_psa_tsh_crp():
    u = UnitConverter()
    v_psa, u_psa = u.try_convert_lab("psa", 3.5, "ng/mL")
    assert isclose(v_psa or 0.0, 3.5, rel_tol=1e-6) and u_psa == "ng/mL"
    v_tsh, u_tsh = u.try_convert_lab("tsh", 2.1, "mIU/L")
    assert isclose(v_tsh or 0.0, 2.1, rel_tol=1e-6) and u_tsh == "mIU/L"
    v_crp, u_crp = u.try_convert_lab("proteína c reactiva", 5.0, "mg/L")
    assert isclose(v_crp or 0.0, 5.0, rel_tol=1e-6) and u_crp == "mg/L"
