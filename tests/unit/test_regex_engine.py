"""
Unit tests for the RegexEngine.
"""
import pytest
from pathlib import Path
import json
import tempfile
import os

from src.extractors.regex_engine import RegexEngine, PatternMatch, PatternConfig


class TestRegexEngine:
    """Test cases for the regex extraction engine."""
    
    @pytest.fixture
    def temp_patterns_dir(self):
        """Create a temporary directory with test patterns."""
        with tempfile.TemporaryDirectory() as tmpdir:
            patterns_dir = Path(tmpdir)
            
            # Create test medication patterns
            medications_patterns = {
                "metadata": {
                    "version": "1.0.0",
                    "description": "Test medication patterns"
                },
                "patterns": {
                    "drug_name": {
                        "patterns": [
                            {
                                "name": "test_drugs",
                                "pattern": "\\b(?:metformina|omeprazol|aspirina)\\b",
                                "flags": ["IGNORECASE"],
                                "groups": {"drug": 0},
                                "confidence": 0.95
                            }
                        ]
                    },
                    "dose": {
                        "patterns": [
                            {
                                "name": "dose_unit",
                                "pattern": "(?P<value>\\d+)\\s*(?P<unit>mg|g)",
                                "groups": {"value": "value", "unit": "unit"},
                                "context_window": {"left": 20, "right": 20}
                            }
                        ]
                    },
                    "route": {
                        "patterns": [
                            {
                                "name": "oral_route",
                                "pattern": "\\b(?:VO|oral)\\b",
                                "flags": ["IGNORECASE"],
                                "normalized": "VO"
                            }
                        ]
                    }
                },
                "exclusion_patterns": {
                    "patterns": ["alergia a", "suspender"]
                }
            }
            
            with open(patterns_dir / "medications.json", "w") as f:
                json.dump(medications_patterns, f)
            
            # Create test lab patterns
            lab_patterns = {
                "patterns": {
                    "test_names": {
                        "patterns": [
                            {
                                "name": "glucose",
                                "pattern": "\\b(?:glucosa|glicemia)\\b",
                                "flags": ["IGNORECASE"],
                                "groups": {"test_name": 0},
                                "loinc_candidates": ["2345-7"]
                            }
                        ]
                    },
                    "values": {
                        "patterns": [
                            {
                                "name": "numeric_value",
                                "pattern": "(?P<value>\\d+)\\s*(?P<unit>mg/dL)",
                                "groups": {"value": "value", "unit": "unit"}
                            }
                        ]
                    }
                }
            }
            
            with open(patterns_dir / "laboratories.json", "w") as f:
                json.dump(lab_patterns, f)
            
            yield patterns_dir
    
    def test_initialization(self, temp_patterns_dir):
        """Test engine initialization with pattern loading."""
        engine = RegexEngine(temp_patterns_dir)
        
        assert "medications" in engine.patterns
        assert "laboratories" in engine.patterns
        assert "drug_name" in engine.patterns["medications"]
        assert "test_names" in engine.patterns["laboratories"]
    
    def test_extract_medication_drug_name(self, temp_patterns_dir):
        """Test extraction of drug names."""
        engine = RegexEngine(temp_patterns_dir)
        
        text = "El paciente toma Metformina 850 mg VO cada 12 horas"
        matches = engine.extract(text, "medications")
        
        assert len(matches) >= 1
        drug_matches = [m for m in matches if "drug_name" in m.pattern_name]
        assert len(drug_matches) == 1
        assert drug_matches[0].text.lower() == "metformina"
        assert drug_matches[0].span == (17, 27)
    
    def test_extract_medication_dose(self, temp_patterns_dir):
        """Test extraction of medication doses."""
        engine = RegexEngine(temp_patterns_dir)
        
        text = "Omeprazol 20 mg antes del desayuno"
        matches = engine.extract(text, "medications")
        
        dose_matches = [m for m in matches if "dose" in m.pattern_name]
        assert len(dose_matches) == 1
        assert dose_matches[0].groups["value"] == "20"
        assert dose_matches[0].groups["unit"] == "mg"
    
    def test_extract_with_context(self, temp_patterns_dir):
        """Test context extraction."""
        engine = RegexEngine(temp_patterns_dir)
        
        text = "Diagnóstico: Diabetes. Tratamiento: Metformina 850 mg VO"
        matches = engine.extract(text, "medications")
        
        drug_matches = [m for m in matches if "drug_name" in m.pattern_name]
        assert len(drug_matches) == 1
        
        # Check context includes surrounding text
        assert "Tratamiento:" in drug_matches[0].context
        assert drug_matches[0].context_span[0] < drug_matches[0].span[0]
        assert drug_matches[0].context_span[1] > drug_matches[0].span[1]
    
    def test_exclusion_patterns(self, temp_patterns_dir):
        """Test that exclusion patterns filter out matches."""
        engine = RegexEngine(temp_patterns_dir)
        
        text1 = "Prescribir Omeprazol 20 mg"
        text2 = "Alergia a Omeprazol"
        text3 = "Suspender Omeprazol"
        
        matches1 = engine.extract(text1, "medications")
        matches2 = engine.extract(text2, "medications")
        matches3 = engine.extract(text3, "medications")
        
        # Should find match in text1 but not in text2 or text3
        drug_matches1 = [m for m in matches1 if "drug_name" in m.pattern_name]
        drug_matches2 = [m for m in matches2 if "drug_name" in m.pattern_name]
        drug_matches3 = [m for m in matches3 if "drug_name" in m.pattern_name]
        
        assert len(drug_matches1) == 1
        assert len(drug_matches2) == 0  # Excluded by "alergia a"
        assert len(drug_matches3) == 0  # Excluded by "suspender"
    
    def test_extract_medications_grouped(self, temp_patterns_dir):
        """Test grouped medication extraction."""
        engine = RegexEngine(temp_patterns_dir)
        
        text = "Metformina 850 mg VO cada 12 horas y Omeprazol 20 mg VO"
        medications = engine.extract_medications(text)
        
        assert len(medications) == 2
        
        # Check first medication
        assert medications[0]["drug"].lower() == "metformina"
        assert medications[0]["dose_value"] == "850"
        assert medications[0]["dose_unit"] == "mg"
        assert medications[0]["route"] == "VO"
        
        # Check second medication
        assert medications[1]["drug"].lower() == "omeprazol"
        assert medications[1]["dose_value"] == "20"
        assert medications[1]["dose_unit"] == "mg"
        assert medications[1]["route"] == "VO"
    
    def test_extract_laboratory_values(self, temp_patterns_dir):
        """Test laboratory value extraction."""
        engine = RegexEngine(temp_patterns_dir)
        
        text = "Resultados: Glucosa 120 mg/dL, Hemoglobina 14.5 g/dL"
        labs = engine.extract_laboratories(text)
        
        assert len(labs) >= 1
        
        # Find glucose result
        glucose_lab = next((lab for lab in labs if "glucosa" in lab.get("test_name", "").lower()), None)
        assert glucose_lab is not None
        assert glucose_lab["value"] == "120"
        assert glucose_lab["unit"] == "mg/dL"
        assert glucose_lab["loinc_candidates"] == ["2345-7"]
    
    def test_pattern_config_creation(self, temp_patterns_dir):
        """Test PatternConfig creation from dictionary."""
        engine = RegexEngine(temp_patterns_dir)
        
        pattern_dict = {
            "name": "test_pattern",
            "pattern": "test",
            "flags": ["IGNORECASE"],
            "confidence": 0.8,
            "custom_field": "custom_value"
        }
        
        config = engine._create_pattern_config(pattern_dict)
        
        assert config.name == "test_pattern"
        assert config.pattern == "test"
        assert config.flags == ["IGNORECASE"]
        assert config.confidence == 0.8
        assert config.metadata["custom_field"] == "custom_value"
    
    def test_empty_text_extraction(self, temp_patterns_dir):
        """Test extraction with empty text."""
        engine = RegexEngine(temp_patterns_dir)
        
        matches = engine.extract("", "medications")
        assert matches == []
        
        medications = engine.extract_medications("")
        assert medications == []
    
    def test_case_insensitive_matching(self, temp_patterns_dir):
        """Test case insensitive pattern matching."""
        engine = RegexEngine(temp_patterns_dir)
        
        texts = [
            "METFORMINA 850 mg",
            "Metformina 850 mg",
            "metformina 850 mg",
            "MeTfOrMiNa 850 mg"
        ]
        
        for text in texts:
            matches = engine.extract(text, "medications")
            drug_matches = [m for m in matches if "drug_name" in m.pattern_name]
            assert len(drug_matches) == 1
            assert drug_matches[0].text.lower() == "metformina"
    
    def test_multiple_matches_in_text(self, temp_patterns_dir):
        """Test extraction of multiple matches in the same text."""
        engine = RegexEngine(temp_patterns_dir)
        
        text = "Medicamentos: Metformina 850 mg, Omeprazol 20 mg, Aspirina 100 mg"
        matches = engine.extract(text, "medications")
        
        drug_matches = [m for m in matches if "drug_name" in m.pattern_name]
        assert len(drug_matches) == 3
        
        drug_names = [m.text.lower() for m in drug_matches]
        assert "metformina" in drug_names
        assert "omeprazol" in drug_names
        assert "aspirina" in drug_names
