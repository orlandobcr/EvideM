from __future__ import annotations

import hashlib
from typing import Dict, Any, Tuple, List


def _hash_entries(entries: Dict[str, Dict[str, Any]]) -> str:
    m = hashlib.sha1()
    for canon in sorted(entries.keys()):
        meta = entries[canon] or {}
        code = str(meta.get("loinc") or meta.get("atc") or meta.get("icd10") or meta.get("snomed") or "")
        aliases = ",".join(sorted([str(a) for a in meta.get("aliases", [])]))
        units = ",".join(sorted([str(u) for u in meta.get("units", [])]))
        m.update(f"{canon}|{code}|{aliases}|{units}\n".encode("utf-8"))
    return m.hexdigest()


def detect_alias_collisions(entries: Dict[str, Dict[str, Any]]) -> List[Tuple[str, str]]:
    seen: Dict[str, str] = {}
    collisions: List[Tuple[str, str]] = []
    def norm(s: str) -> str:
        import unicodedata
        s2 = unicodedata.normalize("NFKD", s)
        return "".join(ch for ch in s2 if not unicodedata.combining(ch)).strip().lower()
    for canon, meta in entries.items():
        for name in [canon] + meta.get("aliases", []):
            key = norm(name)
            if key in seen and seen[key] != canon:
                collisions.append((seen[key], canon))
            else:
                seen[key] = canon
    return collisions


def catalog_meta(name: str, entries: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    return {
        "name": name,
        "count": len(entries or {}),
        "hash": _hash_entries(entries or {}),
        "alias_collisions": detect_alias_collisions(entries or {}),
    }
