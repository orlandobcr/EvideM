import json
import os
import tempfile
from pathlib import Path
import subprocess


def test_cli_uses_default_seed_catalogs():
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        inp = base / "in"
        out = base / "out"
        inp.mkdir()
        out.mkdir()

        # Notes designed to hit default seeds (paracetamol, glucosa)
        (inp / "note1.txt").write_text(
            "MEDICAMENTOS: Paracetamol 500 mg VO cada 8 horas.",
            encoding="utf-8",
        )
        (inp / "note2.txt").write_text(
            "LABORATORIO: Glucosa 6.7 mmol/L.",
            encoding="utf-8",
        )

        env = os.environ.copy()
        env.setdefault("PYTHONPATH", str(Path.cwd()))
        env.setdefault("MODEL_DEVICE", "cpu")
        cmd = [
            "python", "scripts/extract_folder.py",
            "--input", str(inp),
            "--output", str(out),
        ]
        res = subprocess.run(cmd, cwd=str(Path.cwd()), env=env, capture_output=True, text=True)
        assert res.returncode == 0, res.stderr

        outs = sorted(out.glob("*.json"))
        assert len(outs) == 2
        data = json.loads(outs[0].read_text(encoding="utf-8"))
        # Ensure events exist
        assert isinstance(data.get("events"), list) and len(data["events"]) >= 1
        # Check at least one medication normalized via ATC or at least one lab normalized via LOINC
        has_atc = any(e.get("attributes", {}).get("atc") for e in data["events"]) or \
                  any(json.loads(p.read_text(encoding="utf-8")).get("events")[0].get("attributes", {}).get("atc") for p in outs if p.name.startswith("note1"))
        has_loinc = any(e.get("attributes", {}).get("loinc") for e in data["events"]) or \
                    any(json.loads(p.read_text(encoding="utf-8")).get("events")[0].get("attributes", {}).get("loinc") for p in outs if p.name.startswith("note2"))
        assert has_atc or has_loinc
