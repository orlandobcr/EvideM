"""
Unit tests for the ClinicalPreprocessor.
"""
import pytest
from src.extractors.preprocessor import ClinicalPreprocessor, PreprocessingConfig
from src.core.entities import TextSection


class TestClinicalPreprocessor:
    """Test cases for clinical text preprocessing."""
    
    def test_initialization(self):
        """Test preprocessor initialization."""
        preprocessor = ClinicalPreprocessor()
        assert preprocessor.config.normalize_unicode
        assert preprocessor.config.detect_sections
        
    def test_empty_text(self):
        """Test handling of empty text."""
        preprocessor = ClinicalPreprocessor()
        result = preprocessor.process("")
        
        assert result["cleaned_text"] == ""
        assert len(result["sections"]) == 0
        assert result["metadata"]["original_length"] == 0
        
    def test_encoding_fixes(self):
        """Test fixing common encoding issues."""
        preprocessor = ClinicalPreprocessor()
        
        # Test Spanish character encoding issues
        text = "DiagnÃ³stico: HipertensiÃ³n arterial"
        result = preprocessor.process(text)
        
        assert "Diagnóstico" in result["cleaned_text"]
        assert "Hipertensión" in result["cleaned_text"]
        assert "Ã³" not in result["cleaned_text"]
        
    def test_unicode_normalization(self):
        """Test unicode normalization."""
        preprocessor = ClinicalPreprocessor()
        
        # Text with non-breaking spaces and zero-width characters
        text = "Medicación:\u200b Metformina\xa0850mg"
        result = preprocessor.process(text)
        
        assert "\u200b" not in result["cleaned_text"]
        assert "\xa0" not in result["cleaned_text"]
        assert "Metformina 850mg" in result["cleaned_text"]
        
    def test_whitespace_normalization(self):
        """Test whitespace normalization."""
        preprocessor = ClinicalPreprocessor()
        
        text = "Paciente   con    múltiples\n\n\n\nespacios"
        result = preprocessor.process(text)
        
        assert "Paciente con múltiples" in result["cleaned_text"]
        assert "\n\n\n\n" not in result["cleaned_text"]
        
    def test_section_detection(self):
        """Test clinical section detection."""
        preprocessor = ClinicalPreprocessor()
        
        text = """
        ANAMNESIS:
        Paciente refiere dolor abdominal de 3 días de evolución.
        
        MEDICAMENTOS:
        - Omeprazol 20mg VO cada 24 horas
        - Metformina 850mg VO cada 12 horas
        
        LABORATORIO:
        Glucosa: 120 mg/dL
        Hemoglobina: 14.5 g/dL
        """
        
        result = preprocessor.process(text)
        sections = result["sections"]
        
        assert len(sections) >= 3
        
        # Check that sections were detected
        section_types = [s.type for s in sections.values()]
        assert "anamnesis" in section_types
        assert "medicacion" in section_types
        assert "laboratorio" in section_types
        
    def test_section_content_extraction(self):
        """Test that section content is properly extracted."""
        preprocessor = ClinicalPreprocessor()
        
        text = """
        Diagnóstico:
        1. Diabetes mellitus tipo 2
        2. Hipertensión arterial
        
        Plan de manejo:
        Control glucémico estricto
        """
        
        result = preprocessor.process(text)
        sections = result["sections"]
        
        # Find diagnostic section
        diag_section = None
        for section in sections.values():
            if section.type == "diagnostico":
                diag_section = section
                break
        
        assert diag_section is not None
        assert "Diabetes mellitus" in diag_section.text
        assert "Hipertensión arterial" in diag_section.text
        
    def test_ocr_artifact_cleaning(self):
        """Test removal of OCR artifacts."""
        preprocessor = ClinicalPreprocessor()
        
        text = """
        Página 1 de 5
        _______________
        
        EVOLUCIÓN CLÍNICA
        • Paciente estable
        ·  Sin signos de alarma
        
        Page 2 of 5
        """
        
        result = preprocessor.process(text)
        cleaned = result["cleaned_text"]
        
        # Page numbers should be removed
        assert "Página 1 de 5" not in cleaned
        assert "Page 2 of 5" not in cleaned
        
        # Separator lines should be removed
        assert "_______________" not in cleaned
        
        # Bullet points should be normalized
        assert "- Paciente estable" in cleaned or "Paciente estable" in cleaned
        
    def test_clean_text_method(self):
        """Test the quick clean_text method."""
        preprocessor = ClinicalPreprocessor()
        
        dirty_text = "DiagnÃ³stico:   Diabetes\n\n\n\nTipo 2"
        clean_text = preprocessor.clean_text(dirty_text)
        
        assert "Diagnóstico: Diabetes" in clean_text
        assert "\n\n\n\n" not in clean_text
        
    def test_split_sentences(self):
        """Test sentence splitting."""
        preprocessor = ClinicalPreprocessor()
        
        text = "Primera oración. Segunda oración! ¿Tercera oración? Cuarta."
        sentences = preprocessor.split_sentences(text)
        
        assert len(sentences) >= 3
        assert any("Primera" in s for s in sentences)
        assert any("Segunda" in s for s in sentences)
        assert any("Tercera" in s for s in sentences)
        
    def test_custom_config(self):
        """Test preprocessor with custom configuration."""
        config = PreprocessingConfig(
            normalize_unicode=False,
            detect_sections=False,
            min_section_length=20
        )
        preprocessor = ClinicalPreprocessor(config)
        
        text = "Test text with Ã³ encoding"
        result = preprocessor.process(text)
        
        # Encoding should still be fixed even with unicode normalization off
        assert "ó" in result["cleaned_text"]
        
        # No sections should be detected
        assert len(result["sections"]) == 1  # Only full_text section
