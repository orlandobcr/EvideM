"""
Clinical text preprocessor with cleaning and section detection.
"""
import re
import unicodedata
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass

from ..core.entities import TextSection
from ..core.constants import SECTION_TYPES


@dataclass
class PreprocessingConfig:
    """Configuration for text preprocessing."""
    normalize_unicode: bool = True
    remove_extra_whitespace: bool = True
    fix_encoding_issues: bool = True
    detect_sections: bool = True
    min_section_length: int = 10
    section_boundary_tokens: List[str] = None
    
    def __post_init__(self):
        if self.section_boundary_tokens is None:
            self.section_boundary_tokens = ["\n\n", "\n", ".", ":", ";"]


class ClinicalPreprocessor:
    """
    Preprocesses clinical text with cleaning and section detection.
    
    This class handles:
    - Unicode normalization
    - Encoding issue fixes
    - Whitespace normalization
    - Clinical section detection
    - Text segmentation
    """
    
    def __init__(self, config: Optional[PreprocessingConfig] = None):
        """Initialize preprocessor with configuration."""
        self.config = config or PreprocessingConfig()
        self._compile_patterns()
        
    def _compile_patterns(self):
        """Compile regex patterns for efficiency."""
        # Common encoding issues in Spanish text
        self.encoding_fixes = {
            # Lowercase vowels with accents
            '\xc3\xa1': 'á',  # Ã¡
            '\xc3\xa9': 'é',  # Ã©
            '\xc3\xad': 'í',  # Ã­
            '\xc3\xb3': 'ó',  # Ã³
            '\xc3\xba': 'ú',  # Ãº
            '\xc3\xb1': 'ñ',  # Ã±
            # Uppercase vowels with accents
            '\xc3\x81': 'Á',  # Ã
            '\xc3\x89': 'É',  # Ã‰
            '\xc3\x8d': 'Í',  # Ã
            '\xc3\x93': 'Ó',  # Ã"
            '\xc3\x9a': 'Ú',  # Ãš
            '\xc3\x91': 'Ñ',  # Ã'
            # Special punctuation
            '\xc2\xbf': '¿',  # Â¿
            '\xc2\xa1': '¡',  # Â¡
            '\xc2\xb0': '°',  # Â°
            # Quotes and dashes
            '\xe2\x80\x9c': '"',  # â€œ
            '\xe2\x80\x9d': '"',  # â€
            '\xe2\x80\x98': "'",  # â€˜
            '\xe2\x80\x99': "'",  # â€™
            '\xe2\x80\x94': '—',  # â€"
            '\xe2\x80\x93': '–',  # â€"
            '\xe2\x80\xa6': '...',  # â€¦
        }
        
        # Pattern for multiple whitespaces
        self.whitespace_pattern = re.compile(r'\s+')
        
        # Helper: make accent-insensitive keyword regex
        def accent_insensitive(kw: str) -> str:
            mapping = {
                'a': '[aá]', 'A': '[AÁ]',
                'e': '[eé]', 'E': '[EÉ]',
                'i': '[ií]', 'I': '[IÍ]',
                'o': '[oó]', 'O': '[OÓ]',
                'u': '[uúü]', 'U': '[UÚÜ]',
                'n': '[nñ]', 'N': '[NÑ]',
                'á': '[aá]', 'Á': '[AÁ]',
                'é': '[eé]', 'É': '[EÉ]',
                'í': '[ií]', 'Í': '[IÍ]',
                'ó': '[oó]', 'Ó': '[OÓ]',
                'ú': '[uúü]', 'Ú': '[UÚÜ]',
                'ü': '[uúü]', 'Ü': '[UÚÜ]',
                'ñ': '[nñ]', 'Ñ': '[NÑ]'
            }
            out = []
            for ch in kw:
                out.append(mapping.get(ch, re.escape(ch)))
            return ''.join(out)
        
        # Pattern for section headers (case insensitive, accent-insensitive, permissive punctuation)
        section_patterns = []
        for section_type, keywords in SECTION_TYPES.items():
            alt_patterns = [accent_insensitive(kw) for kw in keywords]
            # allow optional punctuation or bullets after header
            pattern = r'(?:^|\n)\s*(?:' + '|'.join(alt_patterns) + r')\s*[\:\.\-–—•·∙◦‣⁃]*\s*(?:\n|$)'
            section_patterns.append((section_type, re.compile(pattern, re.IGNORECASE | re.MULTILINE)))
        self.section_patterns = section_patterns
        
        # OCR artifact patterns
        self.ocr_artifacts = [
            (re.compile(r'[^\S\n]{3,}'), ' '),  # Multiple spaces to single space
            (re.compile(r'\n{3,}'), '\n\n'),     # Multiple newlines to double newline
            (re.compile(r'[-_]{3,}'), ''),       # Remove separator lines
            (re.compile(r'[•·∙◦‣⁃]'), '-'),     # Normalize bullet points
        ]
        
    def process(self, text: str) -> Dict[str, any]:
        """
        Process clinical text with all preprocessing steps.
        
        Args:
            text: Raw clinical text
            
        Returns:
            Dictionary containing:
                - cleaned_text: Preprocessed text
                - sections: Detected sections with metadata
                - metadata: Processing metadata
        """
        if not text:
            return {
                "cleaned_text": "",
                "sections": {},
                "metadata": {"original_length": 0, "cleaned_length": 0}
            }
        
        original_length = len(text)
        
        # Step 1: Fix encoding issues
        if self.config.fix_encoding_issues:
            text = self._fix_encoding(text)
        
        # Step 2: Normalize unicode
        if self.config.normalize_unicode:
            text = self._normalize_unicode(text)
        
        # Step 3: Clean OCR artifacts (before whitespace normalization)
        text = self._clean_ocr_artifacts(text)
        
        # Step 4: Normalize whitespace
        if self.config.remove_extra_whitespace:
            text = self._normalize_whitespace(text)
        
        # Step 5: Detect sections
        sections = {}
        if self.config.detect_sections:
            sections = self._detect_sections(text)
        else:
            # Fallback: return full_text section when detection is disabled
            if text.strip():
                sections = {
                    'full_text': TextSection(
                        name='full_text', type='general', start=0, end=len(text), text=text
                    )
                }
        
        return {
            "cleaned_text": text,
            "sections": sections,
            "metadata": {
                "original_length": original_length,
                "cleaned_length": len(text),
                "sections_found": len(sections),
                "compression_ratio": len(text) / original_length if original_length > 0 else 0
            }
        }
    
    def _fix_encoding(self, text: str) -> str:
        """Fix common encoding issues in Spanish text."""
        for wrong, correct in self.encoding_fixes.items():
            text = text.replace(wrong, correct)
        return text
    
    def _normalize_unicode(self, text: str) -> str:
        """Normalize unicode characters."""
        # Normalize to NFC form (canonical decomposition followed by canonical composition)
        text = unicodedata.normalize('NFC', text)
        
        # Remove zero-width characters
        text = text.replace('\u200b', '').replace('\u200c', '').replace('\u200d', '')
        
        # Replace non-breaking spaces with regular spaces
        text = text.replace('\xa0', ' ')
        
        return text
    
    def _clean_ocr_artifacts(self, text: str) -> str:
        """Remove common OCR artifacts."""
        # Remove page headers/footers first (catch combined forms like "Página 1 de 5" or "Page 1 of 5")
        text = re.sub(r'(?:Página|Pág\.?|Page)\s*\d+\s*(?:de|of)\s*\d+', ' ', text, flags=re.IGNORECASE)
        # Also remove standalone patterns anywhere (not just line edges)
        text = re.sub(r'(?:Página|Pág\.?|Page)\s*\d+', ' ', text, flags=re.IGNORECASE)
        text = re.sub(r'\b\d+\s*(?:de|of)\s*\d+\b', ' ', text, flags=re.IGNORECASE)
        
        # General artifacts
        for pattern, replacement in self.ocr_artifacts:
            text = pattern.sub(replacement, text)
        
        return text
    
    def _normalize_whitespace(self, text: str) -> str:
        """Normalize whitespace while preserving paragraph and line breaks."""
        # Normalize line endings first
        text = text.replace('\r\n', '\n').replace('\r', '\n')
        
        # Collapse multiple spaces (but do not collapse newlines)
        text = re.sub(r'[ \t]{2,}', ' ', text)
        
        # Collapse runs of 3+ newlines to a maximum of two
        text = re.sub(r'\n{3,}', '\n\n', text)

        # Reduce artifacts like "7.2  el 2025-10-20" -> "7.2 el 2025-10-20"
        text = re.sub(r"(\d[\d\.,]*)\s+el\s+", r"\1 el ", text, flags=re.IGNORECASE)
        
        # Trim trailing spaces per line
        lines = [line.rstrip() for line in text.split('\n')]
        text = '\n'.join(lines)
        
        # Global trim
        text = text.strip()
        return text
    
    def _detect_sections(self, text: str) -> Dict[str, TextSection]:
        """
        Detect clinical sections in the text.
        
        Returns:
            Dictionary mapping section names to TextSection objects
        """
        sections = {}
        found_sections = []
        
        # Find all section headers
        for section_type, pattern in self.section_patterns:
            for match in pattern.finditer(text):
                found_sections.append({
                    'type': section_type,
                    'start': match.start(),
                    'end': match.end(),
                    'header': match.group().strip()
                })
        
        # Sort by position
        found_sections.sort(key=lambda x: x['start'])
        
        # Extract section content
        for i, section_info in enumerate(found_sections):
            # Determine section boundaries
            section_start = section_info['end']
            
            # Find the end of this section (start of next section or end of text)
            if i + 1 < len(found_sections):
                section_end = found_sections[i + 1]['start']
            else:
                section_end = len(text)
            
            # Extract section text
            section_text = text[section_start:section_end].strip()
            
            # Only include sections with meaningful content
            if len(section_text) >= self.config.min_section_length:
                section_name = f"{section_info['type']}_{i}"
                sections[section_name] = TextSection(
                    name=section_name,
                    type=section_info['type'],
                    start=section_start,
                    end=section_end,
                    text=section_text
                )
        
        # If no sections found, treat entire text as one section
        if not sections and text.strip():
            sections['full_text'] = TextSection(
                name='full_text',
                type='general',
                start=0,
                end=len(text),
                text=text
            )
        
        return sections
    
    def clean_text(self, text: str) -> str:
        """
        Quick method to just clean text without section detection.
        
        Args:
            text: Raw text to clean
            
        Returns:
            Cleaned text
        """
        if not text:
            return ""
        
        if self.config.fix_encoding_issues:
            text = self._fix_encoding(text)
        
        if self.config.normalize_unicode:
            text = self._normalize_unicode(text)
        
        text = self._clean_ocr_artifacts(text)
        
        if self.config.remove_extra_whitespace:
            text = self._normalize_whitespace(text)
        
        return text
    
    def split_sentences(self, text: str) -> List[str]:
        """
        Split text into sentences for processing.
        
        Args:
            text: Text to split
            
        Returns:
            List of sentences
        """
        # Spanish sentence boundaries
        sentence_endings = re.compile(
            r'(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÑ])|'  # After punctuation before capital
            r'(?<=\n)\s*(?=\S)|'               # After newline
            r'(?<=[.!?])\s*\n'                 # Punctuation at line end
        )
        
        sentences = sentence_endings.split(text)
        
        # Clean and filter sentences
        sentences = [s.strip() for s in sentences if s.strip()]
        
        return sentences
