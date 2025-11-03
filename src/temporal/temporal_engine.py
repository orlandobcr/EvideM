"""
Temporal MVP: normalize Spanish temporal expressions and attach to events.
"""
from __future__ import annotations

import re
from datetime import datetime, date
from typing import Any, Dict, List, Optional, Tuple

from ..core.entities import TemporalInfo, TemporalGranularity


# Numeric dates
DATE_PATTERNS = [
    # 12/09/2025, 12-09-2025, 12.09.2025 (DD/MM/YYYY)
    re.compile(r"\b(\d{1,2})[\-/\.](\d{1,2})[\-/\.]((?:19|20)\d{2})\b"),
    # 2025/09/12 (YYYY/MM/DD) - fallback, parsed only if day can be inferred
    re.compile(r"\b((?:19|20)\d{2})[\-/\.](\d{1,2})[\-/\.]\d{1,2}\b"),
]

# Literal month names/abbreviations
MONTHS = {
    "enero": 1, "ene": 1,
    "febrero": 2, "feb": 2,
    "marzo": 3, "mar": 3,
    "abril": 4, "abr": 4,
    "mayo": 5, "may": 5,
    "junio": 6, "jun": 6,
    "julio": 7, "jul": 7,
    "agosto": 8, "ago": 8,
    "septiembre": 9, "setiembre": 9, "sep": 9,
    "octubre": 10, "oct": 10,
    "noviembre": 11, "nov": 11,
    "diciembre": 12, "dic": 12,
}
LITERAL_DATE = re.compile(r"\b(\d{1,2})\s+de\s+([a-záéíóú]+)\s+de\s+((?:19|20)\d{2})\b", re.IGNORECASE)
LITERAL_MONTH_YEAR = re.compile(r"\b([a-záéíóú]+)\s+de\s+((?:19|20)\d{2})\b", re.IGNORECASE)
YEAR_ONLY = re.compile(r"\b((?:19|20)\d{2})\b")

# Periods: del X al Y (supports both numeric and literal inside matched groups)
PERIOD_NUM = re.compile(r"\bdel\s+(\d{1,2}[\-/\.]\d{1,2}[\-/\.]((?:19|20)\d{2}))\s+al\s+(\d{1,2}[\-/\.]\d{1,2}[\-/\.]((?:19|20)\d{2}))\b", re.IGNORECASE)
PERIOD_LIT = re.compile(r"\bdel\s+(\d{1,2}\s+de\s+[a-záéíóú]+\s+de\s+(?:19|20)\d{2})\s+al\s+(\d{1,2}\s+de\s+[a-záéíóú]+\s+de\s+(?:19|20)\d{2})\b", re.IGNORECASE)

RELATIVE_TERMS = {
    "ayer": -1,
    "hoy": 0,
    "mañana": 1,
}

DURATION_PATTERN = re.compile(r"\b(\d{1,3})\s*(días?|semanas?|meses?|años?)\b", re.IGNORECASE)
FREQ_PATTERN = re.compile(r"\b(cada)\s*(\d{1,3})\s*(h|horas?|d|días?|semanas?)\b", re.IGNORECASE)
SET_WEEKLY = re.compile(r"\b(semanal|semanariamente|una vez a la semana)\b", re.IGNORECASE)
SET_MONTHLY = re.compile(r"\b(mensual|mensualmente|una vez al mes)\b", re.IGNORECASE)

ANCHOR_CUES = {
    "ingreso": "admission",
    "egreso": "discharge",
    "epicrisis": "discharge",
}


def _parse_date(dct: Optional[str], d: int, m: int, y: int) -> Optional[date]:
    try:
        return date(year=y, month=m, day=d)
    except Exception:
        return None


class TemporalEngine:
    def __init__(self, document_creation_time: Optional[str] = None):
        self.dct = None
        if document_creation_time:
            try:
                # Allow YYYY-MM-DD
                self.dct = datetime.strptime(document_creation_time, "%Y-%m-%d").date()
            except Exception:
                self.dct = None

    def _parse_literal_date(self, s: str) -> Optional[date]:
        m = LITERAL_DATE.search(s)
        if not m:
            return None
        d, mon, y = int(m.group(1)), m.group(2).lower(), int(m.group(3))
        mo = MONTHS.get(mon)
        if not mo:
            return None
        return _parse_date(self.dct, d, mo, y)

    def _first_date(self, text: str) -> Optional[date]:
        # Try literal first
        ld = self._parse_literal_date(text)
        if ld:
            return ld
        # Try numeric formats next
        for pat in DATE_PATTERNS:
            m = pat.search(text)
            if m:
                if len(m.groups()) == 3:
                    d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
                    return _parse_date(self.dct, d, mo, y)
        # Relative terms
        low = text.lower()
        for term, _ in RELATIVE_TERMS.items():
            if term in low:
                return self.dct  # anchor to DCT if available; otherwise None
        return None

    def _first_month_year(self, text: str) -> Optional[Tuple[int, int]]:
        m = LITERAL_MONTH_YEAR.search(text)
        if not m:
            return None
        mon, y = m.group(1).lower(), int(m.group(2))
        mo = MONTHS.get(mon)
        if not mo:
            return None
        return (y, mo)

    def _first_year(self, text: str) -> Optional[int]:
        m = YEAR_ONLY.search(text)
        if m:
            return int(m.group(1))
        return None

    def _first_duration(self, text: str) -> Optional[Tuple[int, str]]:
        m = DURATION_PATTERN.search(text)
        if not m:
            return None
        val = int(m.group(1))
        unit = m.group(2).lower()
        return val, unit

    def _first_frequency(self, text: str) -> Optional[Tuple[int, str]]:
        m = FREQ_PATTERN.search(text)
        if not m:
            return None
        val = int(m.group(2))
        unit = m.group(3).lower()
        return val, unit

    def _first_period(self, text: str) -> Optional[Tuple[date, date]]:
        # Numeric period
        m = PERIOD_NUM.search(text)
        if m:
            left, right = m.group(1), m.group(3)
            ld = self._first_date(left)
            rd = self._first_date(right)
            if ld and rd:
                return (ld, rd)
        # Literal period
        m = PERIOD_LIT.search(text)
        if m:
            ld = self._first_date(m.group(1))
            rd = self._first_date(m.group(2))
            if ld and rd:
                return (ld, rd)
        return None

    def _anchor_event(self, text: str) -> Optional[str]:
        low = text.lower()
        for cue, anchor in ANCHOR_CUES.items():
            if cue in low:
                return anchor
        return None

    def attach_temporal(self, attributes: Dict[str, Any], raw_text: str) -> Optional[TemporalInfo]:
        # Period detection first
        period = self._first_period(raw_text)
        if period:
            return TemporalInfo(
                value=None,
                period_start=period[0],
                period_end=period[1],
                granularity=TemporalGranularity.DAY,
                raw_text=raw_text,
            )

        # Absolute date
        dt = self._first_date(raw_text)
        if dt:
            anchor = self._anchor_event(raw_text)
            return TemporalInfo(value=dt, granularity=TemporalGranularity.DAY, raw_text=raw_text, anchor_event=anchor)

        # Month-year
        my = self._first_month_year(raw_text)
        if my:
            y, mo = my
            anchor = self._anchor_event(raw_text)
            # Store as value at first day of month with month granularity
            try:
                val = date(year=y, month=mo, day=1)
                return TemporalInfo(value=val, granularity=TemporalGranularity.MONTH, raw_text=raw_text, anchor_event=anchor)
            except Exception:
                pass

        # Year-only
        y = self._first_year(raw_text)
        if y:
            anchor = self._anchor_event(raw_text)
            try:
                val = date(year=y, month=1, day=1)
                return TemporalInfo(value=val, granularity=TemporalGranularity.YEAR, raw_text=raw_text, anchor_event=anchor)
            except Exception:
                pass

        # Duration
        dur = self._first_duration(raw_text)
        if dur:
            anchor = self._anchor_event(raw_text)
            return TemporalInfo(value=None, is_relative=True, raw_text=f"{dur[0]} {dur[1]}", anchor_event=anchor)

        # Frequency
        freq = self._first_frequency(raw_text)
        if freq:
            anchor = self._anchor_event(raw_text)
            return TemporalInfo(value=None, is_relative=True, raw_text=f"cada {freq[0]} {freq[1]}", anchor_event=anchor)

        # Set expressions (weekly/monthly)
        if SET_WEEKLY.search(raw_text):
            anchor = self._anchor_event(raw_text)
            return TemporalInfo(value=None, is_relative=True, raw_text="semanal", anchor_event=anchor)
        if SET_MONTHLY.search(raw_text):
            anchor = self._anchor_event(raw_text)
            return TemporalInfo(value=None, is_relative=True, raw_text="mensual", anchor_event=anchor)

        return None

    def extract_attribute_times(self, attributes: Dict[str, Any], context_text: str) -> Dict[str, Any]:
        """Infer per-attribute timestamps from context.
        For labs, detect sample vs result; for procedures, detect performed_on.
        Returns a dict with optional keys: sample_time, result_time, performed_on (ISO strings YYYY-MM-DD).
        """
        out: Dict[str, Any] = {}
        low = context_text.lower()
        # Helper to format date
        def _fmt(dt):
            try:
                return dt.isoformat() if hasattr(dt, "isoformat") else None
            except Exception:
                return None
        # Collect all absolute date occurrences with positions
        dates: List[Tuple[int, date]] = []
        for m in LITERAL_DATE.finditer(context_text):
            d, mon, y = int(m.group(1)), m.group(2).lower(), int(m.group(3))
            mo = MONTHS.get(mon)
            if mo:
                dt = _parse_date(self.dct, d, mo, y)
                if dt:
                    dates.append((m.start(), dt))
        for pat in DATE_PATTERNS:
            for m in pat.finditer(context_text):
                try:
                    if pat is DATE_PATTERNS[0]:
                        d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
                        dt = _parse_date(self.dct, d, mo, y)
                    else:
                        dt = None
                    if dt:
                        dates.append((m.start(), dt))
                except Exception:
                    continue
        dates.sort(key=lambda x: x[0])
        def _nearest_after(cue_idx: int) -> Optional[date]:
            after = [dt for (pos, dt) in dates if pos >= cue_idx]
            if after:
                return after[0]
            return dates[0][1] if dates else None
        # Direct cue-based search for lab sample/result dates (prefer immediate dd/mm/yyyy or literal)
        def _first_date_after_pos(pos: int) -> Optional[date]:
            # Numeric dd/mm/yyyy from position
            m = DATE_PATTERNS[0].search(context_text, pos)
            if m:
                try:
                    d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
                    return _parse_date(self.dct, d, mo, y)
                except Exception:
                    pass
            # Literal from position
            m2 = LITERAL_DATE.search(context_text, pos)
            if m2:
                try:
                    d, mon, y = int(m2.group(1)), m2.group(2).lower(), int(m2.group(3))
                    mo = MONTHS.get(mon)
                    if mo:
                        return _parse_date(self.dct, d, mo, y)
                except Exception:
                    pass
            return None
        # Lab sample cues
        sample_cue = re.search(r"(se\s+tom(?:o|ó)\s+muestra|muestra\s+tomada|toma\s+de\s+muestra|\bmuestra\b)", low, re.IGNORECASE)
        if sample_cue:
            dt = _first_date_after_pos(sample_cue.end()) or _nearest_after(sample_cue.start())
            if dt:
                out["sample_time"] = _fmt(dt)
                out["sample_granularity"] = "day"
        # Lab result cues
        result_cue = re.search(r"(resultado(?:\s+fue)?\s+el|resultado\s+|informado\s+el|reportado\s+el|\binformado\b|\breportado\b)", low, re.IGNORECASE)
        if result_cue:
            dt = _first_date_after_pos(result_cue.end()) or _nearest_after(result_cue.start())
            if dt:
                out["result_time"] = _fmt(dt)
                out["result_granularity"] = "day"
        # Procedure performed cues
        if any(k in low for k in ("se realizó", "se realizo", "realizado", "realizada", "practicado", "practicada")):
            # Prefer explicit absolute date nearest to the cue
            pidx = min([i for i in [low.find("se realizó"), low.find("se realizo"), low.find("realizado"), low.find("realizada"), low.find("practicado"), low.find("practicada")] if i != -1], default=-1)
            dt = _nearest_after(pidx if pidx >= 0 else 0)
            if dt:
                out["performed_on"] = _fmt(dt)
                out["performed_granularity"] = "day"
            else:
                # Month-year
                my = self._first_month_year(context_text)
                if my:
                    y, mo = my
                    try:
                        from datetime import date as _date
                        out["performed_on"] = _date(y, mo, 1).isoformat()
                        out["performed_granularity"] = "month"
                    except Exception:
                        pass
                else:
                    # Year-only fallback
                    y_only = self._first_year(context_text)
                    if y_only:
                        try:
                            from datetime import date as _date
                            out["performed_on"] = _date(y_only, 1, 1).isoformat()
                            out["performed_granularity"] = "year"
                        except Exception:
                            pass
            return out or {}
        return out or {}
