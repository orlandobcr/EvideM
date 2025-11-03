from src.normalizers.semantic_normalizer import SemanticNormalizer


def test_dx_breadth_common_aliases_map_to_codes():
    sn = SemanticNormalizer()
    surfaces = [
        "IAM",  # infarto agudo de miocardio
        "FA",   # fibrilación auricular
        "IC",   # insuficiencia cardiaca
        "EPOC",
        "ERC",
        "CANCER",
        "asma",
    ]
    for s in surfaces:
        out = sn.normalize_diagnosis(s)
        assert isinstance(out, dict)
        assert out.get("norm")
        assert out.get("icd10") or out.get("snomed")
