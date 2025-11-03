"""
Relation extraction for medications: link drug mentions with attributes (dose, route, form, frequency)
using proximity and sentence boundaries. Designed as a robust fallback when RE transformer models are unavailable.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Tuple, Optional
import re

from .nlp_engine import NERSpan


@dataclass
class LinkedAttributes:
    dose: Optional[Dict[str, Any]]
    route: Optional[Dict[str, Any]]
    form: Optional[Dict[str, Any]]
    frequency: Optional[Dict[str, Any]]
    evidence: Dict[str, Any]


class RelationExtractor:
    """Lightweight relation linker based on proximity and sentence boundaries.

    We prefer nearest attribute within a window; avoid crossing sentence boundaries when possible.
    """

    def __init__(self, window_chars: int = 120):
        self.window_chars = window_chars
        # Simple sentence boundary regex for Spanish punctuation
        self._sent_splitter = re.compile(r"[\.!?\n]\s+")

    def _sentences(self, text: str) -> List[Tuple[int, int]]:
        # Return (start, end) indices of sentences
        spans: List[Tuple[int, int]] = []
        start = 0
        for m in self._sent_splitter.finditer(text):
            end = m.start() + 1  # include punctuation
            if end > start:
                spans.append((start, end))
            start = m.end()
        if start < len(text):
            spans.append((start, len(text)))
        return spans

    @staticmethod
    def _overlap(a: Tuple[int, int], b: Tuple[int, int]) -> int:
        return max(0, min(a[1], b[1]) - max(a[0], b[0]))

    @staticmethod
    def _center_distance(a: Tuple[int, int], b: Tuple[int, int]) -> int:
        ac = (a[0] + a[1]) // 2
        bc = (b[0] + b[1]) // 2
        return abs(ac - bc)

    def _find_sentence(self, sent_spans: List[Tuple[int, int]], span: Tuple[int, int]) -> Tuple[int, int]:
        for s in sent_spans:
            if self._overlap(s, span) > 0 or (span[0] >= s[0] and span[1] <= s[1]):
                return s
        # fallback
        return (0, len(sent_spans) and sent_spans[-1][1] or 0)

    def link_medication_attributes(
        self,
        text: str,
        drug_spans: List[Tuple[str, Tuple[int, int]]],  # list of (drug_text, (start, end))
        attr_spans: List[NERSpan],
        temporal_map: Optional[Dict[str, List[Dict[str, Any]]]] = None,
    ) -> Dict[Tuple[int, int], LinkedAttributes]:
        """Link attributes to each drug span.

        Returns mapping from drug span to LinkedAttributes with simple evidence.
        """
        sent_spans = self._sentences(text)
        # Organize attributes by label
        by_label: Dict[str, List[NERSpan]] = {}
        for s in attr_spans:
            by_label.setdefault(s.label.capitalize(), []).append(s)

        results: Dict[Tuple[int, int], LinkedAttributes] = {}
        for drug_text, dspan in drug_spans:
            d_sent = self._find_sentence(sent_spans, dspan)
            # Candidate pool within window and preferably same sentence
            def pick_best(label: str) -> Optional[Dict[str, Any]]:
                cands = by_label.get(label, [])
                best = None
                best_score = None
                for s in cands:
                    sspan = (s.start, s.end)
                    # window filter
                    if sspan[0] < dspan[0] - self.window_chars or sspan[1] > dspan[1] + self.window_chars:
                        continue
                    # sentence preference
                    in_same_sent = (sspan[0] >= d_sent[0] and sspan[1] <= d_sent[1])
                    dist = self._center_distance(dspan, sspan)
                    score_tuple = (0 if in_same_sent else 1, dist)  # lower is better
                    if best is None or score_tuple < best_score:  # type: ignore
                        best = {
                            "text": s.text,
                            "start": s.start,
                            "end": s.end,
                            "score": s.score,
                            "label": label,
                        }
                        best_score = score_tuple
                return best

            linked = LinkedAttributes(
                dose=pick_best("Dose"),
                route=pick_best("Route"),
                form=pick_best("Form"),
                frequency=pick_best("Frequency"),
                evidence={"strategy": "proximity+sentence"},
            )
            results[dspan] = linked
        return results
