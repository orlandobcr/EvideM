"""
Unit converter for medication doses and lab values.
"""
from __future__ import annotations

from typing import Optional, Tuple, Any, Dict
import re
import os
import json


def _to_float(val: Any) -> Optional[float]:
    if val is None:
        return None
    if isinstance(val, (int, float)):
        return float(val)
    if isinstance(val, str):
        s = val.strip().replace(",", ".")
        try:
            return float(s)
        except Exception:
            return None
    return None


class UnitConverter:
    MASS_TO_MG = {"mcg": 0.001, "µg": 0.001, "ug": 0.001, "mg": 1.0, "g": 1000.0}

    # Defaults for analyte-specific conversions
    _DEFAULT_ANALYTE_CONVERSIONS: Dict[str, Dict[Tuple[str, str], float]] = {
        "glucosa": {
            ("mmol/L", "mg/dL"): 18.0,
            ("mg/dL", "mmol/L"): 1.0 / 18.0,
        },
        "colesterol total": {
            ("mmol/L", "mg/dL"): 38.67,
            ("mg/dL", "mmol/L"): 1.0 / 38.67,
        },
        "hdl colesterol": {
            ("mmol/L", "mg/dL"): 38.67,
            ("mg/dL", "mmol/L"): 1.0 / 38.67,
        },
        "ldl colesterol": {
            ("mmol/L", "mg/dL"): 38.67,
            ("mg/dL", "mmol/L"): 1.0 / 38.67,
        },
        "triglicéridos": {
            ("mmol/L", "mg/dL"): 88.57,
            ("mg/dL", "mmol/L"): 1.0 / 88.57,
        },
        "creatinina": {
            ("µmol/L", "mg/dL"): 0.0113,
            ("mg/dL", "µmol/L"): 88.4,
        },
        "sodio": {
            ("mmol/L", "mEq/L"): 1.0,
            ("mEq/L", "mmol/L"): 1.0,
        },
        "potasio": {
            ("mmol/L", "mEq/L"): 1.0,
            ("mEq/L", "mmol/L"): 1.0,
        },
        "psa": { ("ng/mL", "ng/mL"): 1.0 },
        "tsh": { ("mIU/L", "mIU/L"): 1.0 },
        "proteína c reactiva": { ("mg/L", "mg/L"): 1.0 }
    }

    _DEFAULT_CANONICAL_UNITS: Dict[str, str] = {
        "mg/dl": "mg/dL",
        "mmol/l": "mmol/L",
        "µmol/l": "µmol/L",
        "umol/l": "µmol/L",
        "u/l": "U/L",
        "iu/l": "U/L",
        "uiu/ml": "uIU/mL",
        "miu/l": "mIU/L",
        "ng/dl": "ng/dL",
        "pg/ml": "pg/mL",
        "g/dl": "g/dL",
        "%": "%",
        "10^3/ul": "10^3/uL",
        "ng/ml": "ng/mL",
        "mg/l": "mg/L",
        "meq/l": "mEq/L",
        # common collapsed variants
        "mgdl": "mg/dL",
        "mmoll": "mmol/L",
        "umoll": "µmol/L",
    }

    def __init__(self) -> None:
        # Load optional JSON configs with safe fallback
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        conv_path = os.path.join(base, "config", "lab_unit_conversions.json")
        can_path = os.path.join(base, "config", "lab_canonical_units.json")
        self.ANALYTE_CONVERSIONS = self._DEFAULT_ANALYTE_CONVERSIONS
        self.CANONICAL_UNITS = self._DEFAULT_CANONICAL_UNITS
        try:
            if os.path.exists(conv_path):
                with open(conv_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    # Expect: { analyte: { "pairs": [[src,dst,factor], ...] } }
                    if isinstance(data, dict):
                        convs: Dict[str, Dict[Tuple[str, str], float]] = {}
                        for analyte, meta in data.items():
                            pairs = meta.get("pairs", []) if isinstance(meta, dict) else []
                            table: Dict[Tuple[str, str], float] = {}
                            for p in pairs:
                                if isinstance(p, list) and len(p) == 3:
                                    src, dst, factor = p
                                    try:
                                        table[(str(src), str(dst))] = float(factor)
                                    except Exception:
                                        continue
                            if table:
                                convs[analyte.strip().lower()] = table
                        if convs:
                            self.ANALYTE_CONVERSIONS = convs
        except Exception:
            pass
        try:
            if os.path.exists(can_path):
                with open(can_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, dict) and data:
                        # lowercased keys expected
                        self.CANONICAL_UNITS = {str(k).lower(): str(v) for k, v in data.items()}
        except Exception:
            pass

    def normalize_dose(self, value: Optional[float], unit: Optional[str]) -> Tuple[Optional[float], Optional[str]]:
        if value is None or unit is None:
            return value, unit
        u = unit.lower()
        factor = self.MASS_TO_MG.get(u)
        if factor is None:
            return value, unit
        return value * factor, "mg"

    # Backward compatible wrapper: normalize_mass delegates to normalize_dose
    def normalize_mass(self, value: Any, unit: Optional[str]) -> Tuple[Optional[float], Optional[str]]:
        v = _to_float(value)
        if unit is None:
            return v, None
        u = unit.lower()
        factor = self.MASS_TO_MG.get(u)
        if factor is None:
            # Historical behavior: unknown unit yields (None, None)
            return None, None
        if v is None:
            return None, "mg"
        return v * factor, "mg"

    def canonicalize_lab_unit(self, unit: Optional[str]) -> Optional[str]:
        if unit is None:
            return None
        u = unit.strip()
        # Normalize whitespace around slashes and collapse internal spaces
        u = re.sub(r"\s*/\s*", "/", u)
        u = re.sub(r"\s+", "", u)
        key = u.lower()
        return self.CANONICAL_UNITS.get(key, u)

    # Support both signatures:
    # - try_convert_lab(value, unit)
    # - try_convert_lab(test_norm, value, unit)
    def try_convert_lab(self, *args) -> Tuple[Optional[float], Optional[str]]:
        test_norm: Optional[str] = None
        value: Optional[Any] = None
        unit: Optional[str] = None
        if len(args) == 2:
            value, unit = args
        elif len(args) == 3:
            test_norm, value, unit = args
        else:
            # Unsupported signature
            return None, unit

        v = _to_float(value)
        u_can = self.canonicalize_lab_unit(unit)
        if v is None or u_can is None:
            return v, u_can
        if test_norm:
            t = test_norm.strip().lower()
            convs = self.ANALYTE_CONVERSIONS.get(t)
            if convs:
                for (src, dst), factor in convs.items():
                    if u_can == src:
                        return v * factor, dst
        # No analyte conversion; return canonicalized unit
        return v, u_can
