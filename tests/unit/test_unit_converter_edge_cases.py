"""
Edge-case tests for UnitConverter: comma decimals and unknown units.
"""
from src.normalizers.unit_converter import UnitConverter


def test_normalize_mass_comma_decimal_and_unknown_units():
    u = UnitConverter()

    # Comma decimal: "0,5 g" -> 500 mg
    v, unit = u.normalize_mass("0,5", "g")
    assert v == 500.0 and unit == "mg"

    # Unknown unit returns (None, None)
    v, unit = u.normalize_mass("10", "xyz")
    assert v is None and unit is None

    # None values guarded
    v, unit = u.normalize_mass(None, None)
    assert v is None and unit is None


def test_canonicalize_lab_unit_case_variants():
    u = UnitConverter()
    assert u.canonicalize_lab_unit("mg/dl") == "mg/dL"
    # Uppercase variant should still canonicalize to mg/dL
    assert u.canonicalize_lab_unit("MG/DL") == "mg/dL"
    assert u.canonicalize_lab_unit("mmol/l") == "mmol/L"
    assert u.canonicalize_lab_unit(None) is None


