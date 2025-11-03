"""
RegexEngine sentence-scope exclusions: ensure cues outside tiny context windows
still exclude when within the same sentence.
"""
import json
from pathlib import Path
import tempfile

from src.extractors.regex_engine import RegexEngine


def _write_med_patterns(tmp: Path):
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
        },
        "exclusion_patterns": {"patterns": ["alergia a", "suspender"]}
    }
    (tmp / "medications.json").write_text(json.dumps(patterns), encoding="utf-8")


def test_sentence_scope_excludes_within_sentence():
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        _write_med_patterns(tmp)
        # Engine with sentence-level exclusions
        engine = RegexEngine(tmp, exclusion_scope="sentence")

        # Same sentence: cue appears earlier but not necessarily in tiny context window
        t = (
            "Paciente con alergia a múltiples fármacos, se evita indicar Metformina 500 mg VO."
        )
        matches = engine.extract(t, "medications")
        # No drug_name should survive due to sentence cue
        assert not any(m.metadata.get("section") == "drug_name" for m in matches)


def test_sentence_scope_does_not_exclude_other_sentence():
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        _write_med_patterns(tmp)
        engine = RegexEngine(tmp, exclusion_scope="sentence")

        # Cue in previous sentence; drug appears in next sentence → should not exclude
        t = (
            "Paciente con alergia a algunos fármacos. Se prescribe Metformina 500 mg VO."
        )
        matches = engine.extract(t, "medications")
        assert any(m.metadata.get("section") == "drug_name" for m in matches)


