import tempfile
from pathlib import Path
from src.rules.pack_manager import RulePackManager
from src.extractors.regex_engine import RegexEngine


def test_rule_pack_manager_materialize_structure_and_load():
    # Use real packs_config.json
    packs_cfg = str(Path("src/config/packs_config.json").resolve())
    rpm = RulePackManager(packs_cfg)

    with tempfile.TemporaryDirectory() as td:
        out = Path(td)
        pat_dir = rpm.materialize(core_only=False, diseases=["VIH"], target_dir=out)
        # Core labs file should be renamed to laboratories.json
        assert (pat_dir / "laboratories.json").exists()
        # Disease overlay should be present under diseases/
        assert (pat_dir / "diseases" / "VIH.json").exists()
        # RegexEngine should load without error
        eng = RegexEngine(patterns_dir=pat_dir)
        assert eng is not None
