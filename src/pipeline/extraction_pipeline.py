"""
Minimal extraction pipeline orchestrating Preprocessor and HybridExtractor.
"""
from __future__ import annotations

import time
import uuid
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from ..extractors.preprocessor import ClinicalPreprocessor, PreprocessingConfig
from ..extractors.hybrid_extractor import HybridExtractor, Candidate
from ..catalogs.atc_catalog import ATCCatalog
from ..catalogs.loinc_catalog import LOINCCatalog
from ..catalogs.versioning import catalog_meta
from ..temporal.temporal_engine import TemporalEngine
from ..validators.clinical_validator import ClinicalValidator
from ..temporal.tlink_engine import TLinkEngine
from ..core.entities import ClinicalEvent, EventType, Evidence, ExtractionMethod
from ..rules.disease_detector import DiseaseDetector
from ..rules.pack_manager import RulePackManager
from ..extractors.regex_engine import RegexEngine
from ..core.constants import EXCLUSION_SETTINGS
import tempfile
import os
import json
from ..extractors.nlp_engine import ClinicalNLPEngine
from ..extractors.relation_extractor import RelationExtractor
from ..rules.diseases_policy import canonicalize, is_canonical, get_mode


class ExtractionRequest(BaseModel):
    patient_id: str
    doc_id: str
    dct: Optional[str] = None
    type: Optional[str] = None
    text: str
    sections: Optional[Dict[str, Any]] = None

    @classmethod
    def from_contracts(cls, req: Any) -> "ExtractionRequest":
        """Adapter: build pipeline request from core/contracts ExtractionRequest-like object.
        Supports both Pydantic model_dump() when available and plain dicts.
        """
        data: Dict[str, Any] = {}
        try:
            # Prefer Pydantic model_dump() when available
            if hasattr(req, "model_dump") and callable(getattr(req, "model_dump")):
                data = req.model_dump()
            elif isinstance(req, dict):
                data = req
            else:
                # Fallback: collect attributes from a simple object
                data = {
                    "patient_id": getattr(req, "patient_id", None),
                    "document_id": getattr(req, "document_id", None),
                    "document_date": getattr(req, "document_date", None),
                    "document_type": getattr(req, "document_type", None),
                    "text": getattr(req, "text", None),
                    "metadata": getattr(req, "metadata", None),
                }
        except Exception:
            # Ultimate fallback: if it's a dict, use it; else empty
            data = req if isinstance(req, dict) else {}

        pid = data.get("patient_id")
        did = data.get("document_id")
        dct = data.get("document_date")
        dtype = data.get("document_type")
        text = data.get("text")
        meta = data.get("metadata") or {}
        # Normalize date to ISO string if it's a date/datetime instance
        try:
            if hasattr(dct, "isoformat"):
                dct = dct.isoformat()
        except Exception:
            pass
        return cls(
            patient_id=str(pid),
            doc_id=str(did),
            dct=str(dct) if dct else None,
            type=str(dtype) if dtype else None,
            text=str(text or ""),
            sections={"_meta": meta},
        )


class EventOut(BaseModel):
    event_id: str
    type: str
    attributes: Dict[str, Any]
    confidence: float
    evidence: Dict[str, Any]
    temporal: Optional[Dict[str, Any]] = None


class ExtractionResponse(BaseModel):
    patient_id: str
    doc_id: str
    events: List[EventOut]
    links: List[Dict[str, Any]] = Field(default_factory=list)
    validation_issues: List[Dict[str, Any]] = Field(default_factory=list)
    version: Dict[str, Any] = Field(default_factory=dict)


class ExtractionPipeline:
    def __init__(
        self,
        preprocessor: Optional[ClinicalPreprocessor] = None,
        hybrid: Optional[HybridExtractor] = None,
        atc_catalog: Optional[ATCCatalog] = None,
        loinc_catalog: Optional[LOINCCatalog] = None,
        temporal_engine: Optional[TemporalEngine] = None,
        validator: Optional[ClinicalValidator] = None,
        validator_rules: Optional[Dict[str, Any]] = None,
    ):
        self.pre = preprocessor or ClinicalPreprocessor(PreprocessingConfig())
        # Initialize components
        self.regex = RegexEngine()
        self.nlp = ClinicalNLPEngine()
        self.relex = RelationExtractor()
        # Load catalogs for normalizer if not provided
        # ATC
        atc = atc_catalog
        if atc is None:
            try:
                base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                with open(os.path.join(base, "..", "catalogs", "data", "atc.json"), "r", encoding="utf-8") as f:
                    atc_entries = json.load(f)
                atc = ATCCatalog(atc_entries)
            except Exception:
                atc = None
        # LOINC
        loinc = loinc_catalog
        if loinc is None:
            try:
                base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                with open(os.path.join(base, "..", "catalogs", "data", "loinc.json"), "r", encoding="utf-8") as f:
                    loinc_entries = json.load(f)
                loinc = LOINCCatalog(loinc_entries)
            except Exception:
                loinc = None
        self.hybrid = HybridExtractor(
            regex_engine=self.regex,
            nlp_engine=self.nlp,
            relation_extractor=self.relex,
            atc_catalog=atc,
            loinc_catalog=loinc,
        )
        self.temporal = temporal_engine or TemporalEngine()
        rules = validator_rules
        if rules is None:
            # Try to load from JSON config
            try:
                base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                vpath = os.path.join(base, "config", "validators.json")
                if os.path.exists(vpath):
                    with open(vpath, "r", encoding="utf-8") as f:
                        rules = json.load(f)
            except Exception:
                rules = None
        if rules is None:
            rules = {"enforce_negation_drop": True, "lab_sample_before_result": True, "temporal_consistency": True}
        self.validator = validator or ClinicalValidator(rules=rules)
        self.tlink = TLinkEngine()

    def _section_text(self, pre_out: Dict[str, Any], section_type: str) -> Optional[str]:
        for sec in pre_out["sections"].values():
            if getattr(sec, "type", "").lower() == section_type.lower():
                return sec.text
        # Fallback: full_text
        full = pre_out["sections"].get("full_text")
        return full.text if full else None

    def run(self, req: ExtractionRequest) -> ExtractionResponse:
        start = time.time()
        pre_out = self.pre.process(req.text)
        # Reset DCT for current document
        self.temporal = TemporalEngine(document_creation_time=req.dct)

        # Determine disease packs
        # Extract meta from sections hack (until we formalize request meta)
        meta = {}
        if isinstance(req.sections, dict) and "_meta" in req.sections:
            meta = req.sections.get("_meta", {})
        force_diseases = meta.get("diseases", [])
        auto = meta.get("auto_diseases", True)
        topk = int(meta.get("max_disease_packs", 2))

        packs_loaded = ["core"]
        disease_scores = {}
        diseases_sel: List[str] = []
        # Load diseases canonicalization via centralized policy
        mode = get_mode()

        def _canon(d: str) -> str:
            return canonicalize(d)

        dropped_non_canonical: List[str] = []

        if force_diseases:
            raw = [str(d).strip() for d in force_diseases if str(d).strip()]
            mapped = [_canon(d) for d in raw]
            # Track dropped ones (empty after canonicalize in canonical_only)
            for original, mapped_code in zip(raw, mapped):
                if not mapped_code:
                    dropped_non_canonical.append(original)
            diseases_sel = [m for m in mapped if m]
            # Only append canonical/accepted codes
            if diseases_sel:
                packs_loaded.extend(diseases_sel)
        elif auto:
            # Run detector
            base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            sig_path = os.path.join(base, "config", "disease_signals.json")
            thr_path = os.path.join(base, "config", "thresholds.json")
            thr = {}
            try:
                if os.path.exists(thr_path):
                    with open(thr_path, "r", encoding="utf-8") as f:
                        thr = json.load(f).get("disease_detection_threshold", {})
            except Exception:
                thr = {}
            det = DiseaseDetector(sig_path, thresholds=thr, topk=topk)
            sections_names = [s.name for s in pre_out["sections"].values()] if isinstance(pre_out.get("sections"), dict) else []
            disease_scores, auto_sel = det.detect(pre_out["cleaned_text"], sections=sections_names)
            diseases_sel = auto_sel
            if diseases_sel:
                packs_loaded.extend(diseases_sel)

        # Materialize packs for RegexEngine
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        packs_path = os.path.join(base, "config", "packs_config.json")
        rpm = RulePackManager(packs_path)
        with tempfile.TemporaryDirectory() as td:
            from pathlib import Path
            tmpdir = Path(td)
            pat_dir = rpm.materialize(core_only=False, diseases=diseases_sel, target_dir=tmpdir)
            # Rebuild RegexEngine with materialized packs
            self.regex = RegexEngine(patterns_dir=pat_dir, exclusion_scope=EXCLUSION_SETTINGS.get("scope", "context"), exclusion_window=EXCLUSION_SETTINGS.get("window", None))

        # Extract medications from Medicacion section (or full text fallback)
        med_text = self._section_text(pre_out, "medicacion") or pre_out["cleaned_text"]
        disease_ctx = diseases_sel[0] if diseases_sel else None
        meds: List[Candidate] = self.hybrid.extract_medications(med_text, section_type="medicacion", disease_context=disease_ctx)

        # Extract labs from Laboratorio section (or full text fallback)
        lab_text = self._section_text(pre_out, "laboratorio") or pre_out["cleaned_text"]
        labs: List[Candidate] = self.hybrid.extract_labs(lab_text, section_type="laboratorio", disease_context=disease_ctx)

        # Extract diagnoses and procedures (MVP via regex + semantic normalization)
        dx_text = pre_out["cleaned_text"]
        self.regex = getattr(self, 'regex', RegexEngine())
        raw_dx = self.regex.extract_diagnoses(dx_text)
        raw_proc = self.regex.extract_procedures(dx_text)
        dx_events: List[EventOut] = []
        proc_events: List[EventOut] = []
        for d in raw_dx:
            eid = f"ev-{uuid.uuid4().hex[:8]}"
            dn = self.hybrid.sem_norm.normalize_diagnosis(d.get("dx_name", ""))
            attrs = {**d, **({"dx_norm": dn.get("norm") } if dn.get("norm") else {}), **({"icd10": dn.get("icd10")} if dn.get("icd10") else {}), **({"snomed": dn.get("snomed")} if dn.get("snomed") else {})}
            # Attach attribute-level time if present in context
            atimes = self.temporal.extract_attribute_times(attrs, d.get("context", ""))
            attrs.update(atimes or {})
            # Attach temporal info from context
            tinfo = self.temporal.attach_temporal(attrs, d.get("context", ""))
            tdict = None
            if tinfo:
                tdict = {
                    "value": getattr(tinfo.value, "isoformat", lambda: None)() if tinfo.value else None,
                    "period_start": getattr(tinfo.period_start, "isoformat", lambda: None)() if tinfo.period_start else None,
                    "period_end": getattr(tinfo.period_end, "isoformat", lambda: None)() if tinfo.period_end else None,
                    "granularity": tinfo.granularity.value if getattr(tinfo, "granularity", None) else None,
                    "is_relative": tinfo.is_relative,
                    "anchor_event": tinfo.anchor_event,
                    "raw_text": tinfo.raw_text,
                }
            ev = EventOut(event_id=eid, type="condition", attributes=attrs, confidence=float(d.get("confidence", 0.9)), evidence={"sources": [{"engine": "regex", "confidence": float(d.get("confidence", 0.9))}], "context": d.get("context", "")}, temporal=tdict)
            dx_events.append(ev)
        for p in raw_proc:
            eid = f"ev-{uuid.uuid4().hex[:8]}"
            pn = self.hybrid.sem_norm.normalize_procedure(p.get("proc_name", ""))
            attrs = {**p, **({"proc_norm": pn.get("norm") } if pn.get("norm") else {}), **({"snomed": pn.get("snomed")} if pn.get("snomed") else {})}
            atimes = self.temporal.extract_attribute_times(attrs, p.get("context", ""))
            attrs.update(atimes or {})
            tinfo = self.temporal.attach_temporal(attrs, p.get("context", ""))
            tdict = None
            if tinfo:
                tdict = {
                    "value": getattr(tinfo.value, "isoformat", lambda: None)() if tinfo.value else None,
                    "period_start": getattr(tinfo.period_start, "isoformat", lambda: None)() if tinfo.period_start else None,
                    "period_end": getattr(tinfo.period_end, "isoformat", lambda: None)() if tinfo.period_end else None,
                    "granularity": tinfo.granularity.value if getattr(tinfo, "granularity", None) else None,
                    "is_relative": tinfo.is_relative,
                    "anchor_event": tinfo.anchor_event,
                    "raw_text": tinfo.raw_text,
                }
            ev = EventOut(event_id=eid, type="procedure", attributes=attrs, confidence=float(p.get("confidence", 0.9)), evidence={"sources": [{"engine": "regex", "confidence": float(p.get("confidence", 0.9))}], "context": p.get("context", "")}, temporal=tdict)
            proc_events.append(ev)

        events_out: List[EventOut] = []
        raw_events: List[EventOut] = []
        for cand in meds + labs:
            eid = f"ev-{uuid.uuid4().hex[:8]}"
            # Attach temporal info MVP using candidate context text
            temporal = self.temporal.attach_temporal(cand.attributes, cand.context or cand.text)
            # Attach attribute-level times for labs
            if cand.kind == "laboratory":
                atimes = self.temporal.extract_attribute_times(cand.attributes, cand.context or cand.text)
                cand.attributes.update(atimes or {})
            ev_evidence = dict(cand.evidence or {})
            ev_evidence["context"] = cand.context or ""
            # Serialize temporal info
            tdict = None
            if temporal:
                tdict = {
                    "value": getattr(temporal.value, "isoformat", lambda: None)() if temporal.value else None,
                    "period_start": getattr(temporal.period_start, "isoformat", lambda: None)() if temporal.period_start else None,
                    "period_end": getattr(temporal.period_end, "isoformat", lambda: None)() if temporal.period_end else None,
                    "granularity": temporal.granularity.value if getattr(temporal, "granularity", None) else None,
                    "is_relative": temporal.is_relative,
                    "anchor_event": temporal.anchor_event,
                    "raw_text": temporal.raw_text,
                }
            ev = EventOut(
                event_id=eid,
                type=cand.kind,
                attributes={**cand.attributes, **({"temporal_raw": temporal.raw_text} if temporal and temporal.raw_text else {})},
                confidence=cand.confidence,
                evidence=ev_evidence,
                temporal=tdict,
            )
            raw_events.append(ev)

        # Convert EventOut to ClinicalEvent-like structure for validation (minimal)
        cevents = []
        for ev in raw_events:
            # Heuristic event_type mapping
            etype = None
            if ev.type == "laboratory":
                # If value present => result, else order
                attrs = ev.attributes
                if ("value_std" in attrs and attrs["value_std"] is not None) or ("value" in attrs and attrs["value"] is not None):
                    etype = EventType.LAB_RESULT
                else:
                    etype = EventType.LAB_ORDER
            elif ev.type == "medication":
                etype = EventType.MEDICATION
            elif ev.type == "condition":
                # FHIR-aligned: conditions correspond to diagnoses in our internal model
                etype = EventType.CONDITION
            # Build minimal Evidence with context for validator rules
            ctx = (ev.evidence or {}).get("context", "")
            section_name = "medicacion" if ev.type == "medication" else ("laboratorio" if ev.type == "laboratory" else (""))
            cevidence = Evidence(
                text="",
                section=section_name,
                span=(0, 0),
                context=ctx,
                extraction_method=ExtractionMethod.HYBRID,
            )
            # Coerce attribute-level date fields to ISO strings
            iso_attrs = dict(ev.attributes)
            for fld in ("sample_time", "result_time", "performed_on"):
                val = iso_attrs.get(fld)
                try:
                    if hasattr(val, "isoformat"):
                        iso_attrs[fld] = val.isoformat()
                except Exception:
                    pass
            # Reconstruct TemporalInfo from ev.temporal if present
            tinfo = None
            if ev.temporal:
                from datetime import date as _date
                def _parse(d: Optional[str]):
                    if not d:
                        return None
                    try:
                        y, m, dd = [int(x) for x in d.split("-")]
                        return _date(y, m, dd)
                    except Exception:
                        return None
                try:
                    from ..core.entities import TemporalInfo as _TI, TemporalGranularity as _TG
                    tinfo = _TI(
                        value=_parse(ev.temporal.get("value")),
                        period_start=_parse(ev.temporal.get("period_start")),
                        period_end=_parse(ev.temporal.get("period_end")),
                        granularity=_TG(ev.temporal.get("granularity").lower()) if ev.temporal.get("granularity") else None,
                        is_relative=bool(ev.temporal.get("is_relative", False)),
                        anchor_event=ev.temporal.get("anchor_event"),
                        raw_text=ev.temporal.get("raw_text"),
                    )
                except Exception:
                    tinfo = None
            cevents.append(ClinicalEvent(
                event_id=ev.event_id,
                event_type=etype or EventType.MEDICATION,
                attributes=iso_attrs,
                raw_text="",
                temporal=tinfo,
                evidence=cevidence,
                confidence=ev.confidence,
            ))

        # Run validator (issues not yet attached to response body in MVP)
        _, issues = self.validator.validate(cevents)

        events_out.extend(raw_events)
        # Also include diagnoses and procedures
        events_out.extend(dx_events)
        events_out.extend(proc_events)

        # TLINKs MVP: lab BEFORE result links and lexical cue links
        e_list = [e.model_dump() for e in events_out]
        tlinks_lab = self.tlink.infer_lab_links(pre_out["cleaned_text"], e_list)
        tlinks_lex = self.tlink.infer_lexical_links(pre_out["cleaned_text"], e_list)
        _all_tlinks = tlinks_lab + tlinks_lex
        # Catalog versioning/metadata
        cat_meta = {}
        try:
            if isinstance(self.hybrid.sem_norm.atc, ATCCatalog):
                cat_meta["atc"] = catalog_meta("ATC", getattr(self.hybrid.sem_norm.atc, "entries", {}))
        except Exception:
            pass
        try:
            if isinstance(self.hybrid.sem_norm.loinc, LOINCCatalog):
                cat_meta["loinc"] = catalog_meta("LOINC", getattr(self.hybrid.sem_norm.loinc, "entries", {}))
        except Exception:
            pass
        # ICD-10 and SNOMED from seeds loaded in SemanticNormalizer
        try:
            if isinstance(self.hybrid.sem_norm._icd10, dict):
                cat_meta["icd10"] = catalog_meta("ICD-10", self.hybrid.sem_norm._icd10)
        except Exception:
            pass
        try:
            if isinstance(self.hybrid.sem_norm._snomed, dict):
                cat_meta["snomed"] = catalog_meta("SNOMED", self.hybrid.sem_norm._snomed)
        except Exception:
            pass
        version = {
            "ruleset": "regex-json-v1",
            "models": {
                "med_attr": "medspaner/roberta-es-clinical-trials-medic-attr-ner",
                "temporal": "medspaner/roberta-es-clinical-trials-temporal-ner",
                "neg_spec": "medspaner/roberta-es-clinical-trials-neg-spec-ner",
            },
            "temporal_mvp": True,
            "validator_mvp": True,
            "tlinks_mvp": True,
            "tlinks_count": len(_all_tlinks),
            "packs_loaded": packs_loaded,
            "disease_detection": disease_scores,
            "catalogs": cat_meta,
        }

        # Convert issues to dicts
        issues_out: List[Dict[str, Any]] = [
            {
                "severity": i.severity,
                "rule_name": i.rule_name,
                "description": i.description,
                "affected_events": i.affected_events,
                "suggestion": i.suggestion,
            }
            for i in issues
        ]
        # Add non-canonical warning issues if any were dropped
        if dropped_non_canonical:
            issues_out.append({
                "severity": "warning",
                "rule_name": "non_canonical_disease_forced",
                "description": f"Forced diseases dropped due to canonical policy: {dropped_non_canonical}",
                "affected_events": [],
                "suggestion": "Use canonical Spanish codes only (e.g., VIH, CANCER, ERC, ARTRITIS, HTA, DM2, HTA_DM)",
            })

        resp = ExtractionResponse(
            patient_id=req.patient_id,
            doc_id=req.doc_id,
            events=events_out,
            links=_all_tlinks,
            validation_issues=issues_out,
            version=version,
        )
        _ = time.time() - start
        return resp
