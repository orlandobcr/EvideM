"""
RulePackManager: load/compile rule packs and provide patterns to RegexEngine.
"""
from __future__ import annotations

from typing import Dict, List
import json
import os
from pathlib import Path
from .diseases_policy import canonicalize


class RulePackManager:
    def __init__(self, packs_config_path: str):
        self.config_path = packs_config_path
        self.cfg = self._load_json(packs_config_path)

    @staticmethod
    def _load_json(path: str) -> Dict:
        if not os.path.exists(path):
            return {}
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def list_core_files(self) -> List[str]:
        core = self.cfg.get("core", {})
        files: List[str] = []
        for _, arr in core.items():
            files.extend(arr)
        return files

    def list_disease_files(self, diseases: List[str]) -> List[str]:
        dd = self.cfg.get("disease", {})
        files: List[str] = []
        for d in diseases:
            c = canonicalize(d)
            if not c:
                # Skip non-canonical in canonical_only mode
                continue
            # Try exact, UPPER, lower keys
            entry = dd.get(c) or dd.get(c.upper()) or dd.get(c.lower())
            if not entry:
                continue
            for _, arr in entry.items():
                files.extend(arr)
        return files

    def materialize(self, core_only: bool, diseases: List[str], target_dir: Path) -> Path:
        """Copy referenced pack files into a temp directory structure RegexEngine expects.
        Layout:
        target_dir/*.json (core)
        target_dir/diseases/*.json (disease packs)
        """
        target_dir.mkdir(parents=True, exist_ok=True)
        (target_dir / "diseases").mkdir(exist_ok=True)
        core_files = self.list_core_files()
        dis_files = self.list_disease_files(diseases) if not core_only else []
        # Copy files preserving content; write core to root, disease to diseases/
        for f in core_files:
            src = Path(f)
            name = src.name
            if src.stem.lower() == "labs":
                name = "laboratories.json"
            dst = target_dir / name
            dst.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
        for f in dis_files:
            src = Path(f)
            name = src.stem
            dst = target_dir / "diseases" / f"{name}.json"
            dst.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
        return target_dir
