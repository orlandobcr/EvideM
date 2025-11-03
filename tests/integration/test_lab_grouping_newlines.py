from src.extractors.hybrid_extractor import HybridExtractor


def test_lab_grouping_with_newline_between_name_and_value():
    extractor = HybridExtractor()
    text = "LABORATORIO: Glucosa:\n 6.7 mmol/L."
    cands = extractor.extract_labs(text, section_type="laboratorio")

    assert isinstance(cands, list)
    assert len(cands) >= 1

    # Accept either normalized or raw attributes depending on available catalogs
    found = False
    for c in cands:
        name = (c.attributes.get("test_norm") or c.attributes.get("test_name") or "").lower()
        unit_std = c.attributes.get("unit_std") or c.attributes.get("unit")
        val_std = c.attributes.get("value_std") or c.attributes.get("value")
        if ("glucosa" in name or name):
            if unit_std:
                u = str(unit_std)
                try:
                    v = float(str(val_std).replace(",", "."))
                except Exception:
                    v = None
                if u.lower() == "mmol/l" and v is not None and abs(v - 6.7) < 1e-3:
                    found = True
                    break
                if u.lower() == "mg/dl" and v is not None and abs(v - 120.6) < 0.2:
                    found = True
                    break

    assert found, "Expected a grouped glucose lab candidate with mmol/L or mg/dL and ~6.7 mmol/L equivalent value"
