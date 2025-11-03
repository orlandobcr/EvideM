"""
Integration test verifying:
- RelationExtractor links attributes (dose/route/frequency) to drug spans
- ATC catalog normalization attaches canonical name and ATC code

No mocks; real HF pipelines on CPU.
"""
import os

import pytest

from src.catalogs.atc_catalog import ATCCatalog
from src.extractors.hybrid_extractor import HybridExtractor


@pytest.fixture(scope="session", autouse=True)
def force_cpu():
    os.environ.setdefault("MODEL_DEVICE", "cpu")
    yield


def test_relation_linking_and_atc_normalization():
    # Minimal ATC catalog for Spanish tokens
    catalog = ATCCatalog(
        entries={
            "metformina": {"atc": "A10BA02", "aliases": ["metformina", "metformin"]},
            "omeprazol": {"atc": "A02BC01", "aliases": ["omeprazol", "omeprazole"]},
        }
    )

    extractor = HybridExtractor(atc_catalog=catalog)

    text = (
        "ANAMNESIS: Paciente con DM2.\n\n"
        "MEDICAMENTOS: Metformina 850 mg VO cada 12 horas.\n\n"
        "EVOLUCIÓN: control metabólico en curso."
    )

    cands = extractor.extract_medications(text, section_type="medicacion")
    assert isinstance(cands, list)
    assert len(cands) >= 1

    # Check the first candidate has at least one attribute and catalog normalization
    c0 = cands[0]
    assert c0.attributes.get("drug", "")
    # At least one of these attributes should be present from regex and/or relation linking
    assert (
        "dose_value" in c0.attributes
        or "route" in c0.attributes
        or "frequency_value" in c0.attributes
    )
    # Catalog normalization
    assert c0.attributes.get("drug_norm") in {"metformina", "omeprazol"}
    assert c0.attributes.get("atc") in {"A10BA02", "A02BC01"}


