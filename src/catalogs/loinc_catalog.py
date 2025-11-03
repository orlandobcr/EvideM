"""
LOINC catalog utilities for laboratory test normalization.
"""
from __future__ import annotations

from typing import Dict, Optional, Union, List
from rapidfuzz import fuzz, process
import unicodedata


class LOINCCatalog:
    def __init__(self, entries: Optional[Dict[str, Dict]] = None):
        # entries: canonical_name -> {"loinc": code, "aliases": [..], "units": [..]}
        self.entries = entries or {}
        self._surface_to_key: Dict[str, str] = {}
        for canon, meta in self.entries.items():
            self._surface_to_key[self._norm(canon)] = canon
            for alias in meta.get("aliases", []):
                self._surface_to_key[self._norm(alias)] = canon

    @staticmethod
    def _norm(s: str) -> str:
        s = unicodedata.normalize("NFKD", s)
        s = "".join(ch for ch in s if not unicodedata.combining(ch))
        return s.strip().lower()

    @staticmethod
    def _norm_unit(u: Optional[str]) -> Optional[str]:
        if not u or not isinstance(u, str):
            return None
        t = u.strip().lower().replace(" ", "")
        # common normalizations
        mapping = {
            "mg/dl": "mg/dL",
            "g/dl": "g/dL",
            "mmol/l": "mmol/L",
            "µmol/l": "µmol/L",
            "umol/l": "µmol/L",
            "meq/l": "mEq/L",
            "uiu/ml": "uIU/mL",
            "miu/l": "mIU/L",
            "pg/ml": "pg/mL",
            "ng/dl": "ng/dL",
            "mg/l": "mg/L",
        }
        return mapping.get(t, u)

    def exists(self, surface: str, min_score: int = 90) -> bool:
        return self.lookup(surface, min_score=min_score) is not None

    def lookup(self, surface: str, min_score: int = 90, unit_hint: Optional[str] = None, section: Optional[str] = None) -> Optional[Union[str, Dict[str, Union[str, List[str]]]]]:
        key = self._norm(surface)
        if key in self._surface_to_key:
            canon = self._surface_to_key[key]
            loinc = self.get_loinc(canon)
            return {"norm": canon, "loinc": loinc} if loinc else {"norm": canon}
        choices = list(self._surface_to_key.keys())
        if not choices:
            return None
        # Get top matches to allow unit-aware tie-break
        results = process.extract(key, choices, scorer=fuzz.WRatio, limit=5)
        results = [r for r in results if r and r[1] >= min_score]
        if not results:
            return None
        # Build candidate list
        candidates: List[str] = []
        for r in results:
            canon = self._surface_to_key[r[0]]
            candidates.append(canon)
        # Prefer unit-compatible candidate
        chosen = candidates[0]
        reason = "best_score"
        if unit_hint:
            norm_unit = self._norm_unit(unit_hint)
            for canon in candidates:
                units = self.get_units(canon) or []
                if norm_unit and norm_unit in units:
                    chosen = canon
                    reason = "unit_match"
                    break
        loinc = self.get_loinc(chosen)
        out: Dict[str, Union[str, List[str]]] = {"norm": chosen}
        if loinc:
            out["loinc"] = loinc
        # Also expose candidate norms for debugging or future use
        out["candidates"] = candidates
        out["chosen_by"] = reason
        return out
        return None

    def get_loinc(self, canonical_name: str) -> Optional[str]:
        meta = self.entries.get(canonical_name)
        return meta.get("loinc") if meta else None

    def get_units(self, canonical_name: str) -> Optional[list]:
        meta = self.entries.get(canonical_name)
        return meta.get("units") if meta else None
