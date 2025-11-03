from src.normalizers.semantic_normalizer import SemanticNormalizer


def test_loinc_alias_glucemia_maps_to_glucose_code():
    sn = SemanticNormalizer()
    out = sn.normalize_lab("glucemia", unit_hint="mg/dL")
    assert isinstance(out, dict)
    assert out.get("norm")
    assert out.get("loinc")  # e.g., 2345-7
    # unit_candidates may be present to suggest canonical units
    assert "unit_candidates" in out


def test_loinc_alias_variants_and_case():
    sn = SemanticNormalizer()
    for surface in ["GLUCOSE", "Glucose", "glucosa", "Glucosa"]:
        out = sn.normalize_lab(surface, unit_hint="mmol/L")
        assert out.get("loinc")
