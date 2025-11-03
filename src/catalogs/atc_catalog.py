"""
ATC-based catalog utilities for medication name validation and normalization.
"""
from __future__ import annotations

from typing import Dict, Optional
from rapidfuzz import fuzz, process
import unicodedata


class ATCCatalog:
    def __init__(self, entries: Optional[Dict[str, Dict]] = None):
        # entries: canonical_name -> {"atc": code, "aliases": [..]}
        self.entries = entries or {}
        # Precompute search corpus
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

    def exists(self, surface: str, min_score: int = 90) -> bool:
        canon = self.lookup(surface, min_score=min_score)
        return canon is not None

    def lookup(self, surface: str, min_score: int = 90) -> Optional[str]:
        if not surface:
            return None
        key = self._norm(surface)
        # exact or normalized match
        if key in self._surface_to_key:
            return self._surface_to_key[key]
        # fuzzy over keys
        choices = list(self._surface_to_key.keys())
        if not choices:
            return None
        match = process.extractOne(key, choices, scorer=fuzz.WRatio)
        if match and match[1] >= min_score:
            return self._surface_to_key[match[0]]
        return None

    def get_atc(self, canonical_name: str) -> Optional[str]:
        meta = self.entries.get(canonical_name)
        if not meta:
            return None
        return meta.get("atc")
