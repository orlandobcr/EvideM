"""
Centralized diseases policy: canonical codes, synonyms, and enforcement mode.
"""
from __future__ import annotations

from typing import Dict, List
import os
import json
from functools import lru_cache


@lru_cache(maxsize=1)
def _load_policy() -> Dict:
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    dpath = os.path.join(base, "config", "diseases.json")
    try:
        if os.path.exists(dpath):
            with open(dpath, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
    except Exception:
        return {}
    return {}


def get_mode() -> str:
    """Return enforcement mode: canonical_only | allow_synonyms_warn | allow_synonyms_silent.
    Backward compatibility: if require_canonical is true, treat as canonical_only.
    Default is canonical_only.
    """
    pol = _load_policy()
    mode = str(pol.get("mode", "")).strip().lower()
    if not mode:
        if bool(pol.get("require_canonical", False)):
            return "canonical_only"
        return "canonical_only"
    if mode in {"canonical_only", "allow_synonyms_warn", "allow_synonyms_silent"}:
        return mode
    return "canonical_only"


def get_canonical_set() -> set[str]:
    pol = _load_policy()
    return set([str(x).upper() for x in (pol.get("canonical", []) or [])])


def get_synonyms() -> Dict[str, str]:
    pol = _load_policy()
    syn = pol.get("synonyms", {}) or {}
    # Normalize keys/values to uppercase
    out: Dict[str, str] = {}
    for k, v in syn.items():
        out[str(k).upper()] = str(v).upper()
    return out


def is_canonical(code: str) -> bool:
    if not code:
        return False
    return code.strip().upper() in get_canonical_set()


def canonicalize(code: str) -> str:
    """Return canonical code or empty string if mode is canonical_only and code is not canonical.
    In allow_synonyms_* modes, map via synonyms if possible; else return uppercase input.
    """
    if not code:
        return ""
    u = code.strip().upper()
    mode = get_mode()
    if mode == "canonical_only":
        return u if is_canonical(u) else ""
    # allow synonyms
    syn = get_synonyms()
    return syn.get(u, u)
