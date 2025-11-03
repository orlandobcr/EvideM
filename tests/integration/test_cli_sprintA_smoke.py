import json
import subprocess
from pathlib import Path


def test_cli_sprintA_smoke_emits_condition_and_procedure_and_attribute_times(tmp_path):
    repo = Path(__file__).resolve().parents[2]
    input_dir = repo / "samples" / "notes_sprintA"
    output_dir = tmp_path / "out"
    output_dir.mkdir(parents=True, exist_ok=True)

    cmd = [
        "python", str(repo / "scripts" / "extract_folder.py"),
        "--input", str(input_dir),
        "--output", str(output_dir),
        "--summary",
    ]
    res = subprocess.run(cmd, cwd=str(repo), capture_output=True, text=True)
    assert res.returncode == 0, f"CLI failed: {res.stderr}\n{res.stdout}"

    json_files = list(output_dir.glob("*.json"))
    assert json_files, "No JSON outputs produced by CLI"

    # Assert at least one condition and one procedure event across outputs
    has_condition = False
    has_procedure = False
    has_lab_attr_times = False
    for jf in json_files:
        data = json.loads(jf.read_text(encoding="utf-8"))
        events = data.get("events", [])
        assert isinstance(events, list)
        for e in events:
            et = e.get("type")
            attrs = e.get("attributes", {})
            if et == "condition" and (attrs.get("dx_norm") and (attrs.get("icd10") or attrs.get("snomed"))):
                has_condition = True
            if et == "procedure" and (attrs.get("proc_norm") and attrs.get("snomed") and attrs.get("performed_on")):
                has_procedure = True
            if et == "laboratory" and (attrs.get("sample_time") or attrs.get("result_time")):
                has_lab_attr_times = True

    assert has_condition, "Expected at least one condition event with normalization"
    assert has_procedure, "Expected at least one procedure event with normalization and performed_on"
    assert has_lab_attr_times, "Expected lab events to include attribute-level times"
