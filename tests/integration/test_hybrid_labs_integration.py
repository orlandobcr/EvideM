from src.extractors.hybrid_extractor import HybridExtractor
from src.catalogs.loinc_catalog import LOINCCatalog


def test_hybrid_extract_labs_loinc_and_units():
    loinc = LOINCCatalog(entries={
        "glucosa": {"loinc": "2345-7", "aliases": ["glucosa", "glicemia", "glucose"], "units": ["mg/dL", "mmol/L"]},
        "hemoglobina": {"loinc": "718-7", "aliases": ["hemoglobina", "hb"], "units": ["g/dL"]},
    })

    extractor = HybridExtractor(loinc_catalog=loinc)

    text = (
        "Resultados de laboratorio: Glucosa 6.7 mmol/L. "
        "Observaciones adicionales extensas sin relevancia clinica para este caso, separando resultados. "
        "Hemoglobina 14.5 g/dl."
    )

    candidates = extractor.extract_labs(text, section_type="laboratorio")
    assert isinstance(candidates, list)
    assert len(candidates) >= 1

    # Find by normalized identifier (LOINC) rather than surface name
    glucose = None
    hb = None
    for c in candidates:
        if c.attributes.get("loinc") == "2345-7":
            glucose = c
        name = (c.attributes.get("test_norm") or c.attributes.get("test_name") or "").lower()
        if "hemoglobina" in name or c.attributes.get("loinc") == "718-7":
            hb = c

    assert glucose is not None, "Expected a glucose lab candidate"
    assert glucose.attributes.get("loinc") == "2345-7"
    unit = glucose.attributes.get("unit_std")
    assert unit in {"mmol/L", "mg/dL"}
    v = float(glucose.attributes.get("value_std", 0.0))
    if unit == "mmol/L":
        assert abs(v - 6.7) < 1e-3
    elif unit == "mg/dL":
        # 6.7 mmol/L ≈ 120.6 mg/dL
        assert abs(v - 120.6) < 0.2
    # Evidence should indicate regex engine contributed
    assert glucose.evidence.get("sources") and glucose.evidence["sources"][0].get("engine") == "regex"

    # Check hemoglobin is also parsed and canonicalized
    assert hb is not None, "Expected a hemoglobin lab candidate"
    assert hb.attributes.get("unit_std") == "g/dL"
    hv = hb.attributes.get("value_std")
    assert isinstance(hv, (int, float)) and abs(float(hv) - 14.5) < 1e-6
