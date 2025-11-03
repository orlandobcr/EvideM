"""
Tests for SemanticNormalizer.normalize_lab using a minimal LOINC catalog (no mocks).
"""
from src.normalizers.semantic_normalizer import SemanticNormalizer
from src.catalogs.loinc_catalog import LOINCCatalog


def test_normalize_lab_with_minimal_loinc_catalog():
    loinc = LOINCCatalog(entries={
        "glucosa": {"loinc": "2345-7", "aliases": ["glucosa", "glicemia"], "units": ["mg/dL", "mmol/L"]},
        "hemoglobina": {"loinc": "718-7", "aliases": ["hemoglobina"], "units": ["g/dL"]},
    })
    norm = SemanticNormalizer(atc=None, loinc=loinc)

    out = norm.normalize_lab("Glucosa", unit_hint="mg/dl", section="laboratorio")
    assert out.get("norm") == "glucosa"
    assert out.get("loinc") == "2345-7"
    assert out.get("unit_candidates") == ["mg/dL", "mmol/L"]
    assert out.get("unit_hint") == "mg/dl"
    assert out.get("section") == "laboratorio"


