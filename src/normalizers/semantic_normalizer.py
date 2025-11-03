"""
Semantic normalization for medications, lab tests, diagnoses and procedures.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from ..catalogs.atc_catalog import ATCCatalog
from ..catalogs.loinc_catalog import LOINCCatalog
import json, os, unicodedata


class SemanticNormalizer:
    def __init__(self, atc: Optional[ATCCatalog] = None, loinc: Optional[LOINCCatalog] = None):
        self.atc = atc
        self.loinc = loinc
        # Simple per-instance caches (reset by constructing a new normalizer per document if needed)
        self._med_cache: Dict[str, Dict[str, Any]] = {}
        self._lab_cache: Dict[str, Dict[str, Any]] = {}
        self._dx_cache: Dict[str, Dict[str, Any]] = {}
        self._proc_cache: Dict[str, Dict[str, Any]] = {}
        # Load small seed catalogs for ICD-10 and SNOMED
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        try:
            with open(os.path.join(base, "..", "catalogs", "data", "icd10.json"), "r", encoding="utf-8") as f:
                self._icd10 = json.load(f)
        except Exception:
            self._icd10 = {}
        try:
            with open(os.path.join(base, "..", "catalogs", "data", "snomed.json"), "r", encoding="utf-8") as f:
                self._snomed = json.load(f)
        except Exception:
            self._snomed = {}
        # Lazy-load LOINC catalog if not provided
        if self.loinc is None:
            try:
                with open(os.path.join(base, "..", "catalogs", "data", "loinc.json"), "r", encoding="utf-8") as f:
                    loinc_entries = json.load(f)
                self.loinc = LOINCCatalog(loinc_entries)
            except Exception:
                self.loinc = None

    def normalize_medication(self, surface: str) -> Dict[str, Any]:
        key = (surface or "").strip().lower()
        if key in self._med_cache:
            return self._med_cache[key]
        out: Dict[str, Any] = {"raw": surface}
        if not self.atc:
            self._med_cache[key] = out
            return out
        canon = self.atc.lookup(surface)
        if canon:
            out["norm"] = canon
            code = self.atc.get_atc(canon)
            if code:
                out["atc"] = code
        self._med_cache[key] = out
        return out

    def normalize_lab(self, surface: str, unit_hint: Optional[str] = None, section: Optional[str] = None) -> Dict[str, Any]:
        key_raw = (surface or "").strip()
        key_norm = self._norm_key(key_raw)
        if key_norm in self._lab_cache:
            return self._lab_cache[key_norm]
        out: Dict[str, Any] = {"raw": surface}
        if unit_hint is not None:
            out["unit_hint"] = unit_hint
        if section is not None:
            out["section"] = section
        if not self.loinc:
            self._lab_cache[key_norm] = out
            return out
        # lookup by catalog with backward compatibility on signature
        hit = None
        if hasattr(self.loinc, "lookup"):
            try:
                hit = self.loinc.lookup(key_norm, unit_hint=unit_hint, section=section)
            except TypeError:
                hit = self.loinc.lookup(key_norm)
        if hit:
            out["norm"] = hit.get("norm") or key_raw
            cands = hit.get("candidates") or hit.get("loinc_candidates")
            if cands:
                out["loinc_candidates"] = cands
                out["loinc"] = cands[0]
            elif hit.get("loinc"):
                out["loinc"] = hit.get("loinc")
            # expose units from catalog if available
            if hasattr(self.loinc, "get_units"):
                units = self.loinc.get_units(out.get("norm", key_norm))
                if units:
                    out["unit_candidates"] = units
        self._lab_cache[key_norm] = out
        return out

    def normalize_diagnosis(self, surface: str) -> Dict[str, Any]:
        key_raw = (surface or "").strip()
        key = unicodedata.normalize("NFKD", key_raw)
        key = "".join(ch for ch in key if not unicodedata.combining(ch)).lower()
        if key in self._dx_cache:
            return self._dx_cache[key]
        out: Dict[str, Any] = {"raw": surface}
        if not self._icd10 and not self._snomed:
            self._dx_cache[key] = out
            return out
        def _norm(s: str) -> str:
            s2 = unicodedata.normalize("NFKD", s)
            return "".join(ch for ch in s2 if not unicodedata.combining(ch)).strip().lower()
        def _lookup(seed: Dict[str, Dict[str, Any]], s: str, code_key: str) -> Optional[Dict[str, Any]]:
            for canon, meta in seed.items():
                names = [canon] + meta.get("aliases", [])
                if s in [_norm(n) for n in names]:
                    return {"norm": canon, code_key: meta.get(code_key)}
            return None
        # Look up independently in both catalogs and merge
        hit_icd = _lookup(self._icd10, key, "icd10") if self._icd10 else None
        hit_sno = _lookup(self._snomed, key, "snomed") if self._snomed else None
        if hit_icd:
            out.update(hit_icd)
        if hit_sno:
            # Preserve existing norm if present, otherwise set from SNOMED
            if "norm" not in out:
                out["norm"] = hit_sno.get("norm")
            if hit_sno.get("snomed"):
                out["snomed"] = hit_sno["snomed"]
        self._dx_cache[key] = out
        return out

    def normalize_procedure(self, surface: str) -> Dict[str, Any]:
        key_raw = (surface or "").strip()
        key = unicodedata.normalize("NFKD", key_raw)
        key = "".join(ch for ch in key if not unicodedata.combining(ch)).lower()
        if key in self._proc_cache:
            return self._proc_cache[key]
        out: Dict[str, Any] = {"raw": surface}
        if not self._snomed:
            self._proc_cache[key] = out
            return out
        def _norm(s: str) -> str:
            s2 = unicodedata.normalize("NFKD", s)
            return "".join(ch for ch in s2 if not unicodedata.combining(ch)).strip().lower()
        for canon, meta in self._snomed.items():
            names = [canon] + meta.get("aliases", [])
            if key in [_norm(n) for n in names]:
                out["norm"] = canon
                if meta.get("snomed"):
                    out["snomed"] = meta["snomed"]
                break
        self._proc_cache[key] = out
        return out

    def _norm_key(self, s: str) -> str:
        s2 = unicodedata.normalize("NFKD", s or "")
        return "".join(ch for ch in s2 if not unicodedata.combining(ch)).strip().lower()
