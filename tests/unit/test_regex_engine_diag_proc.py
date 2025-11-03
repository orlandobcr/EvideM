from pathlib import Path
from src.extractors.regex_engine import RegexEngine


def _core_rules_dir() -> str:
    # Point directly to core rules directory
    return str(Path(__file__).resolve().parents[2] / "src" / "rules" / "core")


def test_regex_engine_extracts_common_diagnoses():
    eng = RegexEngine(patterns_dir=_core_rules_dir())
    text = "Diagnóstico: hipertensión arterial y DM2. Antecedente de neumonía y COVID-19."
    diags = getattr(eng, "extract_diagnoses")(text)
    # Expect at least two diagnoses matched
    assert isinstance(diags, list) and len(diags) >= 2
    ltexts = [getattr(m, "text", "") or getattr(m, "match_text", "") for m in diags]
    joined = " ".join(ltexts).lower()
    assert "hipertensi" in joined or "hta" in joined
    assert "dm2" in joined or "diabetes" in joined or "diabetes mellitus" in joined


def test_regex_engine_extracts_common_procedures():
    eng = RegexEngine(patterns_dir=_core_rules_dir())
    text = "Procedimientos previos: biopsia y colecistectomía programada."
    procs = getattr(eng, "extract_procedures")(text)
    assert isinstance(procs, list) and len(procs) >= 1
    ltexts = [getattr(m, "text", "") or getattr(m, "match_text", "") for m in procs]
    joined = " ".join(ltexts).lower()
    assert "biops" in joined or "colecistectom" in joined or "cirug" in joined
