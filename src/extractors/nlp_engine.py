"""
NLP-based extraction engine leveraging pre-trained Spanish biomedical models.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from .preprocessor import ClinicalPreprocessor
from ..models.model_loader import ModelLoader
from ..core.constants import MODEL_CONFIGS, THRESHOLDS


@dataclass
class NERSpan:
    text: str
    start: int
    end: int
    label: str
    score: float


class ClinicalNLPEngine:
    """Wraps HF pipelines for clinical NER and related tasks.

    Models (configured via MODEL_CONFIGS):
      - medications (CHEM-like)
      - med_attributes (Dose, Route, Form, Contraindicated)
      - temporal (Age, Date, Duration, Frequency, Time)
      - general (UMLS-7)
      - neg_spec (Neg_cue, Negated, Spec_cue, Speculated)
      - chem_primary / chem_fallback (optional CHEM detectors)
    """

    def __init__(self, model_loader: Optional[ModelLoader] = None, max_len: int = 512, stride: int = 128):
        self.loader = model_loader or ModelLoader()
        self.pipes: Dict[str, Any] = {}
        self.max_len = max_len
        self.stride = stride
        self._init_pipelines()

    def _init_pipelines(self) -> None:
        for key, cfg in MODEL_CONFIGS.items():
            task = cfg.get("task")
            if task == "token-classification":
                self.pipes[key] = self.loader.get_token_classification_pipeline(
                    name=key,
                    model_name=cfg["model_name"],
                    aggregation_strategy="simple",
                    device=None,
                )
            # relation-extraction left for a dedicated module

    # -----------------
    # Windowing helpers
    # -----------------
    def _windows(self, text: str) -> List[Tuple[int, int, str]]:
        if len(text) <= self.max_len:
            return [(0, len(text), text)]
        wins: List[Tuple[int, int, str]] = []
        start = 0
        while start < len(text):
            end = min(len(text), start + self.max_len)
            wins.append((start, end, text[start:end]))
            if end == len(text):
                break
            start = max(start + self.max_len - self.stride, end)  # ensure progress
        return wins

    def _run_tc_pipeline_windowed(self, pipe_key: str, text: str) -> List[NERSpan]:
        if pipe_key not in self.pipes:
            return []
        spans: List[NERSpan] = []
        for offset, end, chunk in self._windows(text):
            outputs = self.pipes[pipe_key](chunk)
            for ent in outputs:
                spans.append(
                    NERSpan(
                        text=ent["word"],
                        start=ent["start"] + offset,
                        end=ent["end"] + offset,
                        label=ent.get("entity_group", ent.get("entity", "")),
                        score=float(ent.get("score", 0.0)),
                    )
                )
        return spans

    # ---------------
    # Public extractors
    # ---------------
    def extract_med_attr_spans(self, text: str) -> List[NERSpan]:
        return self._run_tc_pipeline_windowed("med_attributes", text)

    def extract_temporal_spans(self, text: str) -> List[NERSpan]:
        return self._run_tc_pipeline_windowed("temporal", text)

    def extract_neg_spec_spans(self, text: str) -> List[NERSpan]:
        return self._run_tc_pipeline_windowed("neg_spec", text)

    def extract_umls7_spans(self, text: str) -> List[NERSpan]:
        return self._run_tc_pipeline_windowed("general", text)

    def extract_chem_spans(self, text: str, section_type: Optional[str] = None,
                           catalog_checker: Optional[callable] = None) -> List[NERSpan]:
        """Optional CHEM extraction with guardrails (section gating + catalog)."""
        spans: List[NERSpan] = []
        # Section gating
        if section_type and section_type.lower() not in THRESHOLDS.get("chem_require_section", []):
            return spans
        # Try primary then fallback
        for key in ("chem_primary", "chem_fallback"):
            if key in self.pipes:
                spans.extend(self._run_tc_pipeline_windowed(key, text))
        # Apply threshold and catalog filtering
        filtered: List[NERSpan] = []
        min_score = THRESHOLDS.get("chem_min_score", 0.85)
        require_catalog = THRESHOLDS.get("chem_require_catalog", True)
        for s in spans:
            if s.score < min_score:
                continue
            if require_catalog and catalog_checker is not None:
                if not catalog_checker(s.text):
                    continue
            filtered.append(s)
        return filtered

    # -------------------------------
    # Label mapping to structured data
    # -------------------------------
    def map_med_attr(self, spans: List[NERSpan]) -> Dict[str, List[Dict[str, Any]]]:
        """Group medication attribute spans by label into simple dict lists."""
        out: Dict[str, List[Dict[str, Any]]] = {"Dose": [], "Route": [], "Form": [], "Contraindicated": []}
        min_score = THRESHOLDS.get("med_attr_min_score", 0.75)
        for s in spans:
            if s.score < min_score:
                continue
            label = s.label.capitalize()
            if label in out:
                out[label].append({"text": s.text, "start": s.start, "end": s.end, "score": s.score})
        return out

    def map_temporal(self, spans: List[NERSpan]) -> Dict[str, List[Dict[str, Any]]]:
        out: Dict[str, List[Dict[str, Any]]] = {"Age": [], "Date": [], "Duration": [], "Frequency": [], "Time": []}
        min_score = THRESHOLDS.get("temporal_min_score", 0.5)
        for s in spans:
            if s.score < min_score:
                continue
            label = s.label.capitalize()
            if label in out:
                out[label].append({"text": s.text, "start": s.start, "end": s.end, "score": s.score})
        return out

    def map_neg_spec(self, spans: List[NERSpan]) -> Dict[str, List[Tuple[int, int]]]:
        out: Dict[str, List[Tuple[int, int]]] = {"Neg_cue": [], "Negated": [], "Spec_cue": [], "Speculated": []}
        for s in spans:
            lab = s.label
            if lab in out:
                out[lab].append((s.start, s.end))
        return out
