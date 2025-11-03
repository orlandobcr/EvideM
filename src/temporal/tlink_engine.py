"""
TLinkEngine MVP: infer simple temporal relations (TLINKs) for events.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple
import re
import json
import os


class TLinkEngine:
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        # Load config if provided; otherwise try default JSON next to this file
        if config is None:
            config = self._load_default_config()
        self.config = config or {}

        # Sentence splitter (simple heuristic)
        self._sent_splitter = re.compile(r"[\.!?\n]\s+")
        # Lexical cues (compile from config if present)
        before_cues = self.config.get("before_cues", ["antes de", "previo a"])  # type: ignore[list-item]
        after_cues = self.config.get("after_cues", ["después de", "posterior a"])  # type: ignore[list-item]
        overlap_cues = self.config.get("overlap_cues", ["durante", "entre"])  # type: ignore[list-item]

        self._before = re.compile(r"\b(" + "|".join(map(re.escape, before_cues)) + r")\b", re.IGNORECASE)
        self._after = re.compile(r"\b(" + "|".join(map(re.escape, after_cues)) + r")\b", re.IGNORECASE)
        self._overlap = re.compile(r"\b(" + "|".join(map(re.escape, overlap_cues)) + r")\b", re.IGNORECASE)

    @staticmethod
    def _load_default_config() -> Optional[Dict[str, Any]]:
        try:
            base = os.path.dirname(os.path.abspath(__file__))
            cfg_path = os.path.join(base, "config.json")
            if os.path.exists(cfg_path):
                with open(cfg_path, "r", encoding="utf-8") as f:
                    return json.load(f)
        except Exception:
            return None
        return None

    @staticmethod
    def _is_result(ev: Dict[str, Any]) -> bool:
        attrs = ev.get("attributes", {})
        return attrs.get("value_std") is not None or attrs.get("value") is not None

    @staticmethod
    def _test_key(ev: Dict[str, Any]) -> Optional[str]:
        attrs = ev.get("attributes", {})
        return attrs.get("test_norm") or attrs.get("test_name")

    @staticmethod
    def _span_start(ev: Dict[str, Any]) -> int:
        # Prefer test_span / drug_span if present
        attrs = ev.get("attributes", {})
        span = attrs.get("test_span") or attrs.get("drug_span")
        if isinstance(span, (list, tuple)) and len(span) == 2:
            return int(span[0])
        return 0

    def infer_lab_links(self, text: str, events: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Infer BEFORE links from lab order/sample to lab result for same test.
        """
        links: List[Dict[str, Any]] = []
        by_test: Dict[str, List[Dict[str, Any]]] = {}
        for ev in events:
            key = self._test_key(ev)
            if not key:
                continue
            by_test.setdefault(key, []).append(ev)

        for key, evs in by_test.items():
            orders = [e for e in evs if not self._is_result(e)]
            results = [e for e in evs if self._is_result(e)]
            for o in orders:
                for r in results:
                    conf = 0.8
                    if self._span_start(o) <= self._span_start(r):
                        conf = 0.9
                    links.append({
                        "rel": "BEFORE",
                        "source_event_id": o.get("event_id"),
                        "target_event_id": r.get("event_id"),
                        "confidence": conf,
                        "evidence": {"engine": "tlink_mvp", "basis": "lab_order_before_result"},
                    })
        return links

    def infer_lexical_links(self, text: str, events: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Infer TLINKs using lexical cues within sentence scope.

        Heuristic:
        - Split text into sentences
        - For each sentence, collect events whose spans fall inside
        - If BEFORE cue present and two events present, link earlier to later with BEFORE
        - If AFTER cue present and two events present, link later to earlier with AFTER
        - If OVERLAP cue present and two events present, link with OVERLAP
        """
        links: List[Dict[str, Any]] = []
        # Build simple spans (start index) for events
        items: List[Tuple[int, Dict[str, Any]]] = []
        for ev in events:
            items.append((self._span_start(ev), ev))
        items.sort(key=lambda x: x[0])

        # Build sentence spans
        sents: List[Tuple[int, int]] = []
        start = 0
        for m in self._sent_splitter.finditer(text):
            end = m.start() + 1
            if end > start:
                sents.append((start, end))
            start = m.end()
        if start < len(text):
            sents.append((start, len(text)))

        # Assign events to sentences
        for s0, s1 in sents:
            evs = [ev for (pos, ev) in items if s0 <= pos < s1]
            if len(evs) < 2:
                continue
            sent_text = text[s0:s1]
            if self._before.search(sent_text):
                e1, e2 = evs[0], evs[-1]
                links.append({
                    "rel": "BEFORE",
                    "source_event_id": e1.get("event_id"),
                    "target_event_id": e2.get("event_id"),
                    "confidence": 0.75,
                    "evidence": {"engine": "tlink_mvp", "basis": "lex_before_cue"},
                })
            if self._after.search(sent_text):
                e1, e2 = evs[0], evs[-1]
                links.append({
                    "rel": "AFTER",
                    "source_event_id": e2.get("event_id"),
                    "target_event_id": e1.get("event_id"),
                    "confidence": 0.75,
                    "evidence": {"engine": "tlink_mvp", "basis": "lex_after_cue"},
                })
            if self._overlap.search(sent_text):
                e1, e2 = evs[0], evs[-1]
                links.append({
                    "rel": "OVERLAP",
                    "source_event_id": e1.get("event_id"),
                    "target_event_id": e2.get("event_id"),
                    "confidence": 0.6,
                    "evidence": {"engine": "tlink_mvp", "basis": "lex_overlap_cue"},
                })
        # Deduplicate links
        seen = set()
        uniq: List[Dict[str, Any]] = []
        for l in links:
            key = (l["rel"], l["source_event_id"], l["target_event_id"])  # type: ignore[index]
            if key in seen:
                continue
            seen.add(key)
            uniq.append(l)
        return uniq
