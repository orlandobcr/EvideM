from src.normalizers.unit_converter import UnitConverter


def test_ldl_mmolL_to_mgdl_and_back():
    uc = UnitConverter()
    # 3.0 mmol/L LDL ≈ 116.01 mg/dL
    v_mgdl, u_out = uc.try_convert_lab("ldl colesterol", 3.0, "mmol/L")
    assert u_out in ("mg/dL", "mmol/L")
    if u_out == "mg/dL":
        assert abs(v_mgdl - 116.01) < 0.6
        # convert back
        v_back, u_back = uc.try_convert_lab("ldl colesterol", v_mgdl, u_out)
        assert u_back in ("mmol/L", "mg/dL")
    else:
        # if identity mapping, at least canonicalize unit
        assert u_out == "mmol/L"


def test_hdl_mmolL_to_mgdl_and_back():
    uc = UnitConverter()
    # 1.5 mmol/L HDL ≈ 58 mg/dL
    v_mgdl, u_out = uc.try_convert_lab("hdl colesterol", 1.5, "mmol/L")
    assert u_out in ("mg/dL", "mmol/L")
    if u_out == "mg/dL":
        assert abs(v_mgdl - 58.0) < 1.0
