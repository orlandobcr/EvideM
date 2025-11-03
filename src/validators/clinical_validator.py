"""
Clinical Validator MVP: apply simple JSON-configured rules to events.
"""
from __future__ import annotations

from typing import Any, Dict, List, Tuple, Optional
from datetime import date

from ..core.entities import ClinicalEvent, ValidationIssue


class ClinicalValidator:
    def __init__(self, rules: Dict[str, Any] | None = None, context: Optional[Dict[str, Any]] = None):
        # rules example:
        # {
        #   "enforce_negation_drop": true,
        #   "lab_sample_before_result": true,
        #   "dose_sanity": {"metotrexato": {"min_mg": 2, "max_mg": 50}}
        # }
        self.rules = rules or {}
        # Optional context: {"gender": "M"|"F", "diseases": ["VIH", ...]}
        self.context: Dict[str, Any] = context or {}

    def _dose_sanity_check(self, ev: ClinicalEvent) -> Optional[ValidationIssue]:
        ds = self.rules.get("dose_sanity")
        # legacy: dict of drug->{min_mg,max_mg}; new: truthy + use dose_ranges
        if isinstance(ds, dict):
            ranges_cfg = ds
        elif ds:
            ranges_cfg = self.rules.get("dose_ranges") or {}
        else:
            return None
        # only for medications
        if not ev.event_type or ev.event_type.value != "medication_administration":
            return None
        ranges = ranges_cfg
        drug_norm = ev.attributes.get("drug_norm") or ev.attributes.get("drug")
        # normalize key
        key = (drug_norm or "").strip().lower()
        if not key or key not in ranges:
            return None
        dose = ev.attributes.get("dose_value_std") or ev.attributes.get("dose_value")
        unit = ev.attributes.get("dose_unit_std") or ev.attributes.get("dose_unit")
        try:
            dose_f = float(dose)
        except Exception:
            return None
        cfg = ranges[key]
        # Support legacy shape {min_mg,max_mg} or new shape {unit,min,max}
        if "min_mg" in cfg or "max_mg" in cfg:
            unit_cfg = "mg"
            min_v = cfg.get("min_mg")
            max_v = cfg.get("max_mg")
        else:
            unit_cfg = cfg.get("unit")
            min_v = cfg.get("min")
            max_v = cfg.get("max")
        # Only check if unit matches configured unit (or we have std mg)
        if unit_cfg and unit and unit_cfg.lower() != str(unit).lower():
            return None
        if (min_v is not None and dose_f < float(min_v)) or (max_v is not None and dose_f > float(max_v)):
            return ValidationIssue(
                severity="warning",
                rule_name="dose_sanity",
                description=f"Dose {dose_f}{unit or ''} out of configured range for {drug_norm}",
                affected_events=[ev.event_id],
                suggestion="Verify dose or adjust configured range",
            )
        return None

    def _gender_disease_checks(self, ev: ClinicalEvent) -> List[ValidationIssue]:
        issues: List[ValidationIssue] = []
        # Only for medications
        if not ev.event_type or ev.event_type.value != "medication_administration":
            return issues
        drug = (ev.attributes.get("drug_norm") or ev.attributes.get("drug") or "").strip().lower()
        if not drug:
            return issues
        cfg_g = self.rules.get("gender_specific", {}) or {}
        cfg_d = self.rules.get("disease_specific", {}) or {}
        gender = (self.context.get("gender") or "").upper()
        diseases = set([str(d).upper() for d in (self.context.get("diseases") or [])])
        # Gender-only lists
        male_only = set([s.strip().lower() for s in cfg_g.get("male_only", [])])
        female_only = set([s.strip().lower() for s in cfg_g.get("female_only", [])])
        # Pregnancy cues in evidence context
        preg_list = set([s.strip().lower() for s in cfg_g.get("pregnancy_contraindicated_meds", [])])
        ctx = (ev.evidence.context if ev.evidence else "") or ""
        low_ctx = ctx.lower()
        preg_cues = ("embarazo" in low_ctx) or ("gestante" in low_ctx) or ("en estado" in low_ctx) or ("preñez" in low_ctx)
        if gender == "M" and drug in female_only:
            issues.append(ValidationIssue(
                severity="warning",
                rule_name="gender_specific",
                description=f"Medication {drug} is female-only but patient gender is male",
                affected_events=[ev.event_id],
                suggestion="Review medication appropriateness",
            ))
        if gender == "F" and drug in male_only:
            issues.append(ValidationIssue(
                severity="warning",
                rule_name="gender_specific",
                description=f"Medication {drug} is male-only but patient gender is female",
                affected_events=[ev.event_id],
                suggestion="Review medication appropriateness",
            ))
        if preg_cues and drug in preg_list:
            issues.append(ValidationIssue(
                severity="warning",
                rule_name="pregnancy_contraindicated",
                description=f"Medication {drug} is contraindicated in pregnancy",
                affected_events=[ev.event_id],
                suggestion="Avoid during pregnancy or consider alternatives",
            ))
        # Disease-specific checks
        for dis in diseases:
            rules = cfg_d.get(dis)
            if not isinstance(rules, dict):
                continue
            avoid = set([s.strip().lower() for s in rules.get("avoid", [])])
            caution = set([s.strip().lower() for s in rules.get("caution", [])])
            if drug in avoid:
                issues.append(ValidationIssue(
                    severity="warning",
                    rule_name="disease_specific_avoid",
                    description=f"Medication {drug} should be avoided in {dis}",
                    affected_events=[ev.event_id],
                    suggestion="Consider alternatives per disease guidelines",
                ))
            elif drug in caution:
                issues.append(ValidationIssue(
                    severity="info",
                    rule_name="disease_specific_caution",
                    description=f"Medication {drug} requires caution in {dis}",
                    affected_events=[ev.event_id],
                    suggestion="Monitor closely or adjust per guidelines",
                ))
        return issues

    def _lab_plausible_range_check(self, ev: ClinicalEvent) -> Optional[ValidationIssue]:
        cfg = self.rules.get("lab_plausible_ranges")
        if not cfg:
            return None
        if not ev.event_type or ev.event_type.value != "lab_result":
            return None
        # Identify analyte by normalized or raw test name
        analyte = str(ev.attributes.get("test_norm") or ev.attributes.get("test_name") or "").strip().lower()
        if not analyte:
            return None
        rule = cfg.get(analyte)
        if not rule:
            return None
        unit_exp = rule.get("unit")
        v = ev.attributes.get("value_std")
        u = ev.attributes.get("unit_std")
        if v is None or u is None:
            return None
        try:
            vnum = float(v)
        except Exception:
            return None
        # Only check when unit matches expected to avoid misfires
        if unit_exp and str(u) != unit_exp:
            return None
        vmin = rule.get("min")
        vmax = rule.get("max")
        if vmin is not None and vnum < float(vmin):
            return ValidationIssue(
                severity="warning",
                rule_name="lab_plausible_ranges",
                description=f"{analyte} below plausible range: {vnum} {u} < {vmin} {unit_exp}",
                affected_events=[ev.event_id],
                suggestion="Verify value, unit, or conversion",
            )
        if vmax is not None and vnum > float(vmax):
            return ValidationIssue(
                severity="warning",
                rule_name="lab_plausible_ranges",
                description=f"{analyte} above plausible range: {vnum} {u} > {vmax} {unit_exp}",
                affected_events=[ev.event_id],
                suggestion="Verify value, unit, or conversion",
            )
        return None

    def _duplicate_medication_checks(self, meds: List[ClinicalEvent]) -> List[ValidationIssue]:
        if not self.rules.get("duplicate_medication"):
            return []
        # Group by (drug_norm, date_iso if available)
        from collections import defaultdict
        groups: Dict[Tuple[str, Optional[str]], List[ClinicalEvent]] = defaultdict(list)
        for m in meds:
            drug = (m.attributes.get("drug_norm") or m.attributes.get("drug") or "").strip().lower()
            tval = None
            if m.temporal and m.temporal.value:
                v = m.temporal.value
                if isinstance(v, date):
                    tval = v.isoformat()
                else:
                    tval = str(v)
            key = (drug, tval)
            groups[key].append(m)
        issues: List[ValidationIssue] = []
        for (drug, tval), lst in groups.items():
            if drug and len(lst) > 1:
                issues.append(ValidationIssue(
                    severity="info",
                    rule_name="duplicate_medication",
                    description=f"Duplicate medication {drug} on {tval or 'unspecified date'}",
                    affected_events=[e.event_id for e in lst],
                    suggestion="Consider merging duplicates during fusion or verify sourcing",
                ))
        return issues

    def _interaction_checks(self, meds: List[ClinicalEvent]) -> List[ValidationIssue]:
        rules = self.rules.get("interactions")
        if not rules or not isinstance(rules, list):
            return []
        # Build set of present drugs
        present: Dict[str, List[ClinicalEvent]] = {}
        for m in meds:
            d = (m.attributes.get("drug_norm") or m.attributes.get("drug") or "").strip().lower()
            if d:
                present.setdefault(d, []).append(m)
        issues: List[ValidationIssue] = []
        for r in rules:
            try:
                a = str(r.get("a", "")).strip().lower()
                b = str(r.get("b", "")).strip().lower()
                if not a or not b:
                    continue
                if a in present and b in present:
                    sev = r.get("severity") or "warning"
                    rn = r.get("rule_name") or "drug_interaction"
                    sugg = r.get("suggestion") or "Review co-administration per guidelines"
                    affected = [e.event_id for e in present[a]] + [e.event_id for e in present[b]]
                    issues.append(ValidationIssue(
                        severity=str(sev),
                        rule_name=str(rn),
                        description=f"Potential interaction between {a} and {b}",
                        affected_events=affected,
                        suggestion=str(sugg),
                    ))
            except Exception:
                continue
        return issues

    def validate(self, events: List[ClinicalEvent]) -> Tuple[List[ClinicalEvent], List[ValidationIssue]]:
        issues: List[ValidationIssue] = []
        out_events: List[ClinicalEvent] = []

        # Index labs by test name for ordering checks (simple heuristic)
        lab_samples = []
        lab_results = []
        meds: List[ClinicalEvent] = []

        for ev in events:
            # Rule: enforce_negation_drop (check attribute flag)
            if self.rules.get("enforce_negation_drop"):
                if ev.attributes.get("negated") is True:
                    issues.append(ValidationIssue(
                        severity="info",
                        rule_name="enforce_negation_drop",
                        description="Dropped negated event",
                        affected_events=[ev.event_id],
                    ))
                    continue

            # Rule: drop_med_in_allergy_context
            if self.rules.get("drop_med_in_allergy_context") and ev.event_type and ev.event_type.value == "medication_administration":
                ctx = (ev.evidence.context if ev.evidence else "") or ""
                low = ctx.lower()
                if "alergia a" in low:
                    issues.append(ValidationIssue(
                        severity="info",
                        rule_name="drop_med_in_allergy_context",
                        description="Dropped medication mentioned in allergy context",
                        affected_events=[ev.event_id],
                    ))
                    continue

            # Collect labs/meds
            if ev.event_type and ev.event_type.value in ("lab_order", "lab_result"):
                if ev.event_type.value == "lab_order":
                    lab_samples.append(ev)
                else:
                    lab_results.append(ev)
            if ev.event_type and ev.event_type.value == "medication_administration":
                meds.append(ev)

            # Dose sanity
            ds_issue = self._dose_sanity_check(ev)
            if ds_issue:
                issues.append(ds_issue)

            # Gender/disease-specific checks
            issues.extend(self._gender_disease_checks(ev))

            # Rule: flag_lab_missing_value_or_unit
            if self.rules.get("flag_lab_missing_value_or_unit") and ev.event_type and ev.event_type.value in ("lab_order", "lab_result"):
                val = ev.attributes.get("value") or ev.attributes.get("value_std")
                unit = ev.attributes.get("unit") or ev.attributes.get("unit_std")
                # If result event and value or unit missing, warn
                if ev.event_type.value == "lab_result" and (val is None or unit is None):
                    issues.append(ValidationIssue(
                        severity="warning",
                        rule_name="flag_lab_missing_value_or_unit",
                        description="Lab result missing value or unit",
                        affected_events=[ev.event_id],
                        suggestion="Verify extraction or source text",
                    ))

            # Rule: lab_plausible_ranges
            pr_issue = self._lab_plausible_range_check(ev)
            if pr_issue:
                issues.append(pr_issue)

            out_events.append(ev)

        # Temporal consistency (new): verify sample_time <= result_time and temporal.value alignment
        if self.rules.get("temporal_consistency"):
            # Labs: attribute-level times
            for r in lab_results:
                rs = r.attributes.get("sample_time")
                rr = r.attributes.get("result_time")
                if rs and rr and str(rs) > str(rr):
                    issues.append(ValidationIssue(
                        severity="warning",
                        rule_name="temporal_consistency",
                        description=f"Inconsistent lab times for {r.attributes.get('test_name') or r.attributes.get('test_norm')}: sample after result",
                        affected_events=[r.event_id],
                        suggestion="Ensure sample_time <= result_time",
                    ))
            # Procedures: performed_on vs temporal.value
            for ev in out_events:
                if ev.event_type and ev.event_type.value == "procedure":
                    po = ev.attributes.get("performed_on")
                    tv = getattr(ev.temporal, "value", None) if ev.temporal else None
                    if po and tv and str(po) != str(tv):
                        issues.append(ValidationIssue(
                            severity="info",
                            rule_name="temporal_consistency",
                            description="Procedure performed_on differs from temporal.value",
                            affected_events=[ev.event_id],
                            suggestion="Normalize to a single authoritative date",
                        ))

        # Rule: lab_sample_before_result (prefer attribute-level times if present)
        if self.rules.get("lab_sample_before_result"):
            for r in lab_results:
                r_name = r.attributes.get("test_name") or r.attributes.get("test_norm")
                # prefer attribute timestamps
                rs = r.attributes.get("sample_time")
                rr = r.attributes.get("result_time")
                if rs and rr:
                    if rs > rr:
                        issues.append(ValidationIssue(
                            severity="warning",
                            rule_name="lab_sample_before_result",
                            description=f"Sample after result for test {r_name}",
                            affected_events=[r.event_id],
                            suggestion="Adjust timestamps or verify extraction",
                        ))
                else:
                    # naive: find any sample with same test name (if available) and compare dates
                    r_time = getattr(r.temporal, "value", None) if r.temporal else None
                    for s in lab_samples:
                        s_name = s.attributes.get("test_name") or s.attributes.get("test_norm")
                        s_time = getattr(s.temporal, "value", None) if s.temporal else None
                        if s_name and r_name and s_name == r_name and s_time and r_time and s_time > r_time:
                            issues.append(ValidationIssue(
                                severity="warning",
                                rule_name="lab_sample_before_result",
                                description=f"Sample after result for test {r_name}",
                                affected_events=[s.event_id, r.event_id],
                                suggestion="Adjust timestamps or verify extraction",
                            ))

        # Rule: duplicate_lab_result (simple heuristic: same LOINC and same result_time)
        if self.rules.get("duplicate_lab_result"):
            from collections import defaultdict
            by_key = defaultdict(list)
            for r in lab_results:
                loinc = r.attributes.get("loinc")
                rt = r.attributes.get("result_time")
                if loinc and rt:
                    by_key[(loinc, rt)].append(r)
            for (k, t), lst in by_key.items():
                if len(lst) > 1:
                    issues.append(ValidationIssue(
                        severity="info",
                        rule_name="duplicate_lab_result",
                        description=f"Duplicate lab results for {k} at {t}",
                        affected_events=[e.event_id for e in lst],
                        suggestion="Consider de-duplication in fusion step",
                    ))

        # Rule: duplicate_medication (simple: same drug_norm on same date)
        issues.extend(self._duplicate_medication_checks(meds))

        # Rule: basic drug interactions from config pairs
        issues.extend(self._interaction_checks(meds))

        return out_events, issues
