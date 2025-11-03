from src.normalizers.semantic_normalizer import SemanticNormalizer
from src.catalogs.atc_catalog import ATCCatalog  # not used, but SemanticNormalizer signature kept consistent
from src.catalogs.loinc_catalog import LOINCCatalog  # not used here


def test_normalize_diagnosis_icd10_or_snomed():
    sn = SemanticNormalizer()
    res = sn.normalize_diagnosis("hipertensión arterial")
    assert isinstance(res, dict)
    # Should provide a normalized name and at least one coding system
    assert res.get("norm")
    assert res.get("icd10") or res.get("snomed")


def test_normalize_procedure_snomed():
    sn = SemanticNormalizer()
    res = sn.normalize_procedure("colecistectomía")
    assert isinstance(res, dict)
    assert res.get("norm")
    assert res.get("snomed")


def test_icd10_aliases_and_accents_map_correctly():
    sn = SemanticNormalizer()
    # HTA variants
    out1 = sn.normalize_diagnosis("HTA")
    assert out1.get("icd10") == "I10" and out1.get("norm")
    out2 = sn.normalize_diagnosis("hipertension arterial")
    assert out2.get("icd10") == "I10"
    # DM2 variants
    out3 = sn.normalize_diagnosis("DM2")
    assert out3.get("icd10") == "E11"
    # IAM variants
    out4 = sn.normalize_diagnosis("infarto agudo de miocardio")
    assert out4.get("icd10") == "I21"
    out5 = sn.normalize_diagnosis("IAM")
    assert out5.get("icd10") == "I21"


def test_snomed_procedure_and_dx_aliases():
    sn = SemanticNormalizer()
    # Biopsia aliases
    p1 = sn.normalize_procedure("biopsia")
    assert p1.get("snomed") == "86273004"
    p2 = sn.normalize_procedure("BX")
    assert p2.get("snomed") == "86273004"
    # Fibrilación auricular aliases map as diagnosis (snomed check happens via normalize_diagnosis)
    d1 = sn.normalize_diagnosis("FA")
    assert d1.get("snomed") == "49436004"
