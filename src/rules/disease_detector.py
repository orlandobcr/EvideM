"""
DiseaseDetector: auto-select disease overlays using weighted signals.
"""
from __future__ import annotations

from typing import Dict, List, Tuple
import json
import os
import re
from .diseases_policy import canonicalize


class DiseaseDetector:
    def __init__(self, signals_path: str, thresholds: Dict[str, float] | None = None, topk: int = 2):
        self.topk = topk
        self.signals = self._load_json(signals_path)
        self.thresholds = thresholds or {}
        # Precompile regexes
        self._compiled: Dict[str, Dict[str, List[Tuple[re.Pattern, float]]]] = {}
        for disease, cfg in (self.signals or {}).items():
            comp: Dict[str, List[Tuple[re.Pattern, float]]] = {}
            for key, pairs in cfg.items():
                comp[key] = [(re.compile(fr"\b{re.escape(term)}\b", re.IGNORECASE), float(w)) for term, w in pairs]
            # Compile under the disease key as provided; canonicalization happens at use time
            self._compiled[disease] = comp

    @staticmethod
    def _load_json(path: str) -> Dict:
        if not os.path.exists(path):
            return {}
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def detect(self, text: str, sections: List[str] | None = None) -> Tuple[Dict[str, float], List[str]]:
        text = text or ""
        sec_text = " ".join(sections or [])
        scores: Dict[str, float] = {}
        for disease, comp in self._compiled.items():
            s = 0.0
            for pat, w in comp.get("phrases", []):
                if pat.search(text):
                    s += w
            for pat, w in comp.get("labs", []):
                if pat.search(text):
                    s += w
            for pat, w in comp.get("meds", []):
                if pat.search(text):
                    s += w
            for pat, w in comp.get("sections", []):
                if pat.search(sec_text):
                    s += w
            ckey = canonicalize(disease)
            if not ckey:
                # when canonical_only and this key is non-canonical, skip
                continue
            scores[ckey] = min(1.0, max(scores.get(ckey, 0.0), s))
        # Select top-k above thresholds
        sorted_ds = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
        selected: List[str] = []
        for d, sc in sorted_ds:
            thr = float(self.thresholds.get(d, 0.6))
            if sc >= thr:
                selected.append(d)
            if len(selected) >= self.topk:
                break
        return scores, selected
