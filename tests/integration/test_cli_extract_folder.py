import json
import os
import tempfile
from pathlib import Path
import subprocess


def test_cli_extract_folder_end_to_end():
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        inp = base / "in"
        out = base / "out"
        inp.mkdir()
        out.mkdir()

        # Create demo notes
        (inp / "note1.txt").write_text(
            "MEDICAMENTOS: Metformina 850 mg VO cada 12 horas.\nLABORATORIO: Glucosa 6.7 mmol/L.",
            encoding="utf-8",
        )
        (inp / "note2.txt").write_text(
            "Se añade Omeprazol 20 mg VO. Resultado: Hemoglobina 14.5 g/dL.",
            encoding="utf-8",
        )

        # Minimal catalogs
        atc = {
            "metformina": {"atc": "A10BA02", "aliases": ["metformina", "metformin"]},
            "omeprazol": {"atc": "A02BC01", "aliases": ["omeprazol", "omeprazole"]},
        }
        loinc = {
            "glucosa": {"loinc": "2345-7", "aliases": ["glucosa", "glicemia", "glucose"], "units": ["mg/dL", "mmol/L"]},
            "hemoglobina": {"loinc": "718-7", "aliases": ["hemoglobina", "hb"], "units": ["g/dL"]},
        }
        atc_path = base / "atc.json"
        loinc_path = base / "loinc.json"
        atc_path.write_text(json.dumps(atc, ensure_ascii=False), encoding="utf-8")
        loinc_path.write_text(json.dumps(loinc, ensure_ascii=False), encoding="utf-8")

        # Run CLI
        env = os.environ.copy()
        env.setdefault("PYTHONPATH", str(Path.cwd()))
        env.setdefault("MODEL_DEVICE", "cpu")
        cmd = [
            "python", "scripts/extract_folder.py",
            "--input", str(inp),
            "--output", str(out),
            "--atc", str(atc_path),
            "--loinc", str(loinc_path),
        ]
        res = subprocess.run(cmd, cwd=str(Path.cwd()), env=env, capture_output=True, text=True)
        assert res.returncode == 0, res.stderr

        # Verify outputs
        outs = sorted(out.glob("*.json"))
        assert len(outs) == 2
        data = json.loads(outs[0].read_text(encoding="utf-8"))
        assert "patient_id" in data and "events" in data
        assert isinstance(data["events"], list) and len(data["events"]) >= 1
