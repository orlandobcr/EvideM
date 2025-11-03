"""
Hybrid extractor: merges RegexEngine and ClinicalNLPEngine outputs.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple, Callable

from .regex_engine import RegexEngine
from .nlp_engine import ClinicalNLPEngine, NERSpan
from .relation_extractor import RelationExtractor
from ..catalogs.atc_catalog import ATCCatalog
from ..catalogs.loinc_catalog import LOINCCatalog
from ..core.constants import THRESHOLDS, EXCLUSION_SETTINGS
from ..normalizers.semantic_normalizer import SemanticNormalizer
from ..normalizers.unit_converter import UnitConverter
import json
import os


@dataclass
class Candidate:
    kind: str  # medication, laboratory, procedure
    text: str
    span: tuple[int, int]
    attributes: Dict[str, Any]
    context: str
    evidence: Dict[str, Any]
    confidence: float


class HybridExtractor:
    """Combine high-precision regex with broader-coverage NLP."""

    def __init__(
        self,
        regex_engine: Optional[RegexEngine] = None,
        nlp_engine: Optional[ClinicalNLPEngine] = None,
        relation_extractor: Optional[RelationExtractor] = None,
        atc_catalog: Optional[ATCCatalog] = None,
        loinc_catalog: Optional[LOINCCatalog] = None,
        semantic_normalizer: Optional[SemanticNormalizer] = None,
        unit_converter: Optional[UnitConverter] = None,
    ):
        self.regex = regex_engine or RegexEngine(
            exclusion_scope=EXCLUSION_SETTINGS.get("scope", "context"),
            exclusion_window=EXCLUSION_SETTINGS.get("window", None),
        )
        self.nlp = nlp_engine or ClinicalNLPEngine()
        self.relex = relation_extractor or RelationExtractor()
        self.atc = atc_catalog  # optional
        self.sem_norm = semantic_normalizer or SemanticNormalizer(atc=atc_catalog, loinc=loinc_catalog)
        self.uconv = unit_converter or UnitConverter()
        # Load remove patterns config
        self.remove_cfg = self._load_remove_patterns()

    def _overlap(self, a: tuple[int, int], b: tuple[int, int]) -> int:
        return max(0, min(a[1], b[1]) - max(a[0], b[0]))

    def _apply_neg_spec(self, candidates: List[Candidate], neg_map: Dict[str, List[Tuple[int, int]]]) -> List[Candidate]:
        negated_spans = neg_map.get("Negated", [])
        spec_spans = neg_map.get("Speculated", [])
        spec_penalty = THRESHOLDS.get("speculation_penalty", 0.8)
        kept: List[Candidate] = []
        for c in candidates:
            if any(self._overlap(c.span, sp) > 0 for sp in negated_spans):
                continue
            if any(self._overlap(c.span, sp) > 0 for sp in spec_spans):
                c.confidence *= spec_penalty
            kept.append(c)
        return kept

    def _catalog_checker(self) -> Optional[Callable[[str], bool]]:
        if self.atc is None:
            return None
        return lambda surface: self.atc.exists(surface)

    @staticmethod
    def _normalize_route(route: Optional[str]) -> Optional[str]:
        if not route or not isinstance(route, str):
            return route
        r = route.strip().lower().replace(".", "")
        # common Spanish/abbrev mappings
        if r in {"vo", "oral", "v o", "v/o"}:
            return "PO"
        if r in {"iv", "intravenosa", "intravenoso"}:
            return "IV"
        if r in {"im", "intramuscular"}:
            return "IM"
        if r in {"sc", "subcutanea", "subcutánea", "sq"}:
            return "SC"
        if r in {"sl", "sublingual"}:
            return "SL"
        return route

    @staticmethod
    def _normalize_frequency(text: Optional[str], unit_hint: Optional[str] = None) -> Optional[str]:
        if not text or not isinstance(text, str):
            return None
        import re as _re
        t = text.strip().lower().replace("\n", " ")
        # simple keyword mappings
        if t in {"bid"}:  # twice daily ≈ q12h
            return "q12h"
        if t in {"tid"}:  # three times daily ≈ q8h
            return "q8h"
        if t in {"qid"}:  # four times daily ≈ q6h
            return "q6h"
        if "semanal" in t:
            return "q7d"
        if "mensual" in t:
            return "q30d"
        # cada X horas/días
        m = _re.search(r"c(?:ada)?\s*(\d+)\s*(h|hora|horas)", t)
        if m:
            return f"q{m.group(1)}h"
        m = _re.search(r"c(?:ada)?\s*(\d+)\s*(d|dia|día|dias|días)", t)
        if m:
            return f"q{m.group(1)}d"
        # already in qNh format
        m = _re.search(r"q\s*(\d+)\s*h", t)
        if m:
            return f"q{m.group(1)}h"
        return None

    def extract_medications(self, text: str, section_type: Optional[str] = None, disease_context: Optional[str] = None) -> List[Candidate]:
        # 1) Regex candidates
        rx_meds = self.regex.extract_medications(text, section=section_type, disease_context=disease_context)

        # 2) NLP: attributes + neg/spec + optional CHEM models
        attr_spans = self.nlp.extract_med_attr_spans(text)
        neg_spans = self.nlp.extract_neg_spec_spans(text)
        neg_map = self.nlp.map_neg_spec(neg_spans)

        chem_spans: List[NERSpan] = []
        catalog_checker = self._catalog_checker()
        if section_type:
            chem_spans = self.nlp.extract_chem_spans(text, section_type=section_type, catalog_checker=catalog_checker)

        temporal_map = self.nlp.map_temporal(self.nlp.extract_temporal_spans(text))

        # 3) Relations: link attributes to drug spans
        drug_spans = [(m.get("drug", ""), m.get("drug_span", (0, 0))) for m in rx_meds]
        linked = self.relex.link_medication_attributes(text, drug_spans, attr_spans, temporal_map=temporal_map)

        # 4) Merge regex + NLP + relations + catalog
        candidates = self._merge_medication_candidates(rx_meds, chem_spans, linked)

        # 5) Apply neg/spec filtering
        candidates = self._apply_neg_spec(candidates, neg_map)

        # 6) Semantic normalization + unit conversion on attributes
        for c in candidates:
            if c.kind == "medication":
                drug_raw = c.attributes.get("drug")
                if isinstance(drug_raw, str):
                    norm = self.sem_norm.normalize_medication(drug_raw)
                    # Attach normalized drug data (single source of truth via SemanticNormalizer)
                    if norm.get("norm"):
                        c.attributes.setdefault("drug_norm", norm["norm"])
                    if norm.get("atc"):
                        c.attributes.setdefault("atc", norm["atc"])
                # Standardize dose to mg (backward-compatible)
                dv = c.attributes.get("dose_value_std") or c.attributes.get("dose_value")
                du = c.attributes.get("dose_unit_std") or c.attributes.get("dose_unit")
                v_mg, u_mg = self.uconv.normalize_mass(dv, du)
                if v_mg is not None and u_mg:
                    c.attributes["dose_value_std"] = v_mg
                    c.attributes["dose_unit_std"] = u_mg
                # Normalize route/frequency
                r = c.attributes.get("route")
                r_std = self._normalize_route(r)
                if r_std and r_std != r:
                    c.attributes["route_std"] = r_std
                f_text = c.attributes.get("frequency_normalized") or c.attributes.get("frequency_value")
                f_std = self._normalize_frequency(f_text, c.attributes.get("frequency_unit"))
                if f_std:
                    c.attributes["frequency_normalized"] = f_std
        
        return candidates

    def _merge_medication_candidates(
        self,
        rx_meds: List[Dict[str, Any]],
        chem_spans: List[NERSpan],
        linked: Dict[Tuple[int, int], LinkedAttributes],
    ) -> List[Candidate]:
        candidates: List[Candidate] = []
        agreement_bonus = THRESHOLDS.get("agreement_bonus", 0.10)
        relation_bonus = THRESHOLDS.get("relation_bonus", 0.10)

        for med in rx_meds:
            drug_span = med.get("drug_span", (0, 0))
            drug_text = med.get("drug", "")

            chem_overlap = any(self._overlap(drug_span, (s.start, s.end)) > 0 for s in chem_spans)
            rx_conf = float(med.get("confidence", 0.9))
            conf = rx_conf + (agreement_bonus if chem_overlap else 0.0)

            # Merge attributes from regex and relations
            attrs: Dict[str, Any] = {"drug": drug_text}
            for k in ["dose_value", "dose_unit", "route", "frequency_value", "frequency_unit", "frequency_normalized", "duration_value", "duration_unit"]:
                if k in med:
                    attrs[k] = med[k]

            rel = linked.get(drug_span)
            if rel:
                if rel.dose and "dose_value" not in attrs:
                    attrs["dose_value"] = rel.dose["text"]
                if rel.route and "route" not in attrs:
                    attrs["route"] = rel.route["text"]
                if rel.form and "form" not in attrs:
                    attrs["form"] = rel.form["text"]
                if rel.frequency and "frequency_value" not in attrs:
                    attrs["frequency_value"] = rel.frequency["text"]
                conf = min(1.0, conf + relation_bonus)

            # ATC normalization if catalog present
            evidence_sources = [{"engine": "regex", "confidence": rx_conf}]
            if chem_overlap:
                evidence_sources.append({"engine": "chem", "confidence": 1.0})

            candidates.append(
                Candidate(
                    kind="medication",
                    text=med.get("context", drug_text),
                    span=drug_span,
                    attributes=attrs,
                    context=med.get("context", ""),
                    evidence={"sources": evidence_sources},
                    confidence=conf,
                )
            )

        return candidates

    def extract_labs(self, text: str, section_type: Optional[str] = None, disease_context: Optional[str] = None) -> List[Candidate]:
        """Extract laboratory events via regex and apply LOINC normalization and unit canonicalization."""
        rx_labs = self.regex.extract_laboratories(text, section=section_type, disease_context=disease_context)

        candidates: List[Candidate] = []
        for lab in rx_labs:
            test_name = lab.get("test_name", "")
            unit = lab.get("unit")
            value = lab.get("value")

            # Normalize lab name and attach LOINC via SemanticNormalizer
            norm = self.sem_norm.normalize_lab(test_name, unit_hint=unit, section=section_type)
            if norm.get("norm"):
                lab.setdefault("test_norm", norm.get("norm"))
            if norm.get("loinc"):
                lab.setdefault("loinc", norm.get("loinc"))
            if "unit_candidates" in norm and "unit_candidates" not in lab:
                lab["unit_candidates"] = norm["unit_candidates"]

            # Canonicalize/convert lab units with analyte hint if available
            v_raw = lab.get("value_std") or lab.get("value")
            unit_in = lab.get("unit_std") or lab.get("unit")
            analyte = lab.get("test_norm") or lab.get("test_name")
            v_std, u_std = self.uconv.try_convert_lab(analyte, v_raw, unit_in)
            lab["value_std"], lab["unit_std"] = v_std, u_std

            # Evidence and confidence
            evidence_sources = [{"engine": "regex", "confidence": float(lab.get("confidence", 0.9))}]
            confidence = float(lab.get("confidence", 0.9))

            candidates.append(
                Candidate(
                    kind="laboratory",
                    text=lab.get("context", test_name),
                    span=lab.get("test_span", (0, 0)),
                    attributes={k: v for k, v in lab.items() if k not in ("context", "confidence")},
                    context=lab.get("context", ""),
                    evidence={"sources": evidence_sources},
                    confidence=confidence,
                )
            )

        return candidates

    def _load_remove_patterns(self) -> dict:
        try:
            base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            cfg = os.path.join(base, "config", "remove_patterns.json")
            if os.path.exists(cfg):
                with open(cfg, "r", encoding="utf-8") as f:
                    return json.load(f)
        except Exception:
            return {}
        return {}

    def _apply_remove_patterns(self, cands: List[Candidate], category: str, section: str) -> List[Candidate]:
        cfg = self.remove_cfg.get(category, {})
        global_patterns = [p.lower() for p in cfg.get("global", [])]
        section_patterns = [p.lower() for p in cfg.get("sections", {}).get(section.lower(), [])]
        all_patterns = set(global_patterns + section_patterns)
        if not all_patterns:
            return cands
        out: List[Candidate] = []
        for c in cands:
            ctx = (c.context or c.text or "").lower()
            if any(pat in ctx for pat in all_patterns):
                # drop
                continue
            out.append(c)
        return out
