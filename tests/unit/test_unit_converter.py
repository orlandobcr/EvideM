"""
Unit tests for UnitConverter mass normalization and lab unit canonicalization.
"""
from src.normalizers.unit_converter import UnitConverter


def test_normalize_mass_to_mg():
    u = UnitConverter()
    v, unit = u.normalize_mass("500", "mg")
    assert v == 500.0 and unit == "mg"

    v, unit = u.normalize_mass("0.5", "g")
    assert v == 500.0 and unit == "mg"

    v, unit = u.normalize_mass("1000", "mcg")
    assert v == 1.0 and unit == "mg"


def test_canonicalize_lab_unit_and_try_convert_lab():
    u = UnitConverter()
    assert u.canonicalize_lab_unit("mg/dl") == "mg/dL"
    assert u.canonicalize_lab_unit("mmol/l") == "mmol/L"

    v, unit = u.try_convert_lab("120", "mg/dl")
    assert v == 120.0 and unit == "mg/dL"


