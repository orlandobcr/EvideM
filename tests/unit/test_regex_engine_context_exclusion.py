"""
RegexEngine tests for context windows and exclusion patterns using a temp patterns dir.
"""
import json
from pathlib import Path
import tempfile

from src.extractors.regex_engine import RegexEngine


def _write_patterns(tmp: Path, with_exclusions: bool = True):
    patterns = {
        "patterns": {
            "drug_name": {
                "patterns": [
                    {
                        "name": "drug",
                        "pattern": "\\bmetformina\\b",
                        "flags": ["IGNORECASE"],
                        "groups": {"drug": 0},
                        "confidence": 0.95,
                        "context_window": {"left": 5, "right": 5}
                    }
                ]
            },
            "dose": {
                "patterns": [
                    {
                        "name": "dose",
                        "pattern": "(?P<value>\\d+)\\s*(?P<unit>mg|g|mcg)",
                        "groups": {"value": "value", "unit": "unit"}
                    }
                ]
            }
        }
    }
    if with_exclusions:
        patterns["exclusion_patterns"] = {"patterns": ["alergia a", "suspender"]}

    (tmp / "medications.json").write_text(json.dumps(patterns), encoding="utf-8")


def test_context_window_applied():
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        _write_patterns(tmp, with_exclusions=False)
        engine = RegexEngine(tmp, exclusion_scope="sentence")

        text = "XXYYZ metformina 850 mg VO"
        matches = engine.extract(text, "medications")
        # Find the drug match and verify context window
        drug = next(m for m in matches if 
                    m.metadata.get("section") == "drug_name")
        # context length should be around left + len(match) + right unless near edges
        match_len = drug.span[1] - drug.span[0]
        ctx_len = len(drug.context)
        assert ctx_len >= min(match_len + 1, len(text))
        assert ctx_len <= min(match_len + 10, len(text))  # left=5,right=5


def test_exclusion_patterns_filter_matches():
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        _write_patterns(tmp, with_exclusions=True)
        engine = RegexEngine(tmp, exclusion_scope="sentence")

        # Positive text (should pass)
        t1 = "Prescribir metformina 500 mg"
        # Excluded contexts (match present but context contains exclusion phrase within window)
        t2 = "alergia a metformina 500 mg"
        t3 = "Suspender metformina 500 mg"

        m1 = engine.extract(t1, "medications")
        m2 = engine.extract(t2, "medications")
        m3 = engine.extract(t3, "medications")

        # Drug_name present in m1, but filtered out in m2 and m3
        has_drug = lambda ms: any(
            mm.metadata.get("section") == "drug_name" for mm in ms
        )
        assert has_drug(m1)
        assert not has_drug(m2)
        assert not has_drug(m3)


