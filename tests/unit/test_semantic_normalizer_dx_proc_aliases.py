from src.normalizers.semantic_normalizer import SemanticNormalizer


def test_normalize_diagnosis_aliases_icd10_snomed_presence():
    sn = SemanticNormalizer()
    for surface in ["HTA", "DM2", "neumonía", "covid 19", "COVID19"]:
        res = sn.normalize_diagnosis(surface)
        assert isinstance(res, dict)
        assert res.get("norm")
        assert res.get("icd10") or res.get("snomed")


def test_normalize_procedure_no_diacritics_alias():
    sn = SemanticNormalizer()
    # Intentionally omit accent
    res = sn.normalize_procedure("colecistectomia")
    assert isinstance(res, dict)
    assert res.get("norm")
    assert res.get("snomed")
