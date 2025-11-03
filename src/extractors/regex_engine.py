"""
Regex-based extraction engine with context extraction and evidence tracking.
"""
import re
import unicodedata
import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, field
from collections import defaultdict
from types import SimpleNamespace

from ..core.entities import (
    ClinicalEvent, Evidence, TextSpan, ExtractionMethod,
    EventType, ClinicalCode
)
from ..core.constants import CONTEXT_WINDOW, CONFIDENCE_THRESHOLDS


logger = logging.getLogger(__name__)


@dataclass
class PatternMatch:
    """Represents a single pattern match with context."""
    pattern_name: str
    text: str
    span: Tuple[int, int]
    groups: Dict[str, str]
    context: str
    context_span: Tuple[int, int]
    confidence: float
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PatternConfig:
    """Configuration for a single extraction pattern."""
    name: str
    pattern: str
    flags: List[str] = field(default_factory=list)
    groups: Dict[str, Union[str, int]] = field(default_factory=dict)
    context_window: Dict[str, int] = field(default_factory=dict)
    confidence: float = 0.95
    normalized: Optional[str] = None
    category: Optional[str] = None
    exclusion_patterns: List[str] = field(default_factory=list)
    required_context: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


class RegexEngine:
    """
    Rule-based extraction engine using regex patterns.
    
    Features:
    - JSON-based pattern configuration
    - Context extraction with configurable windows
    - Evidence tracking with spans
    - Exclusion pattern support
    - Confidence scoring
    """
    
    def __init__(
        self,
        patterns_dir: Optional[Union[str, Path]] = None,
        exclusion_scope: str = "sentence",  # default to sentence-scoped exclusions
        exclusion_window: Optional[Dict[str, int]] = None,  # used when scope="window"
    ):
        """
        Initialize the regex engine.
        
        Args:
            patterns_dir: Directory containing pattern JSON files
        """
        self.patterns_dir = Path(patterns_dir) if patterns_dir else Path(__file__).parent / "patterns"
        self.patterns: Dict[str, Dict[str, List[PatternConfig]]] = {}
        self.compiled_patterns: Dict[str, Dict[str, List[Tuple[re.Pattern, PatternConfig]]]] = {}
        self._load_patterns()
        # Exclusion configuration
        self.exclusion_scope = exclusion_scope
        self.exclusion_window = exclusion_window or {"left": 50, "right": 50}
        # Precompile a simple sentence splitter for sentence-level exclusions
        self._sent_splitter = re.compile(r"[\.!?\n]\s+")
        
    def _load_patterns(self):
        """Load all pattern files from the patterns directory."""
        if not self.patterns_dir.exists():
            logger.warning(f"Patterns directory not found: {self.patterns_dir}")
            return
            
        # Load general patterns
        for pattern_file in self.patterns_dir.glob("*.json"):
            if pattern_file.stem != "__init__":
                self._load_pattern_file(pattern_file)
        
        # Load disease-specific patterns
        diseases_dir = self.patterns_dir / "diseases"
        if diseases_dir.exists():
            for pattern_file in diseases_dir.glob("*.json"):
                self._load_pattern_file(pattern_file, is_disease_specific=True)
    
    def _load_pattern_file(self, file_path: Path, is_disease_specific: bool = False):
        """Load patterns from a JSON file."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            category = file_path.stem
            if is_disease_specific:
                category = f"disease_{category.lower()}"
            
            self.patterns[category] = {}
            self.compiled_patterns[category] = {}
            
            # Process pattern sections
            patterns_data = data.get('patterns', {})
            for section_name, section_data in patterns_data.items():
                if 'patterns' in section_data:
                    pattern_configs = []
                    compiled_patterns = []
                    
                    for pattern_dict in section_data['patterns']:
                        config = self._create_pattern_config(pattern_dict)
                        pattern_configs.append(config)
                        
                        # Compile pattern
                        flags = self._get_regex_flags(config.flags)
                        compiled = re.compile(config.pattern, flags)
                        compiled_patterns.append((compiled, config))
                    
                    self.patterns[category][section_name] = pattern_configs
                    self.compiled_patterns[category][section_name] = compiled_patterns
            
            # Load exclusion patterns if present
            if 'exclusion_patterns' in data:
                self._load_exclusion_patterns(category, data['exclusion_patterns'])
                
            logger.info(f"Loaded patterns from {file_path.name}")
            
        except Exception as e:
            logger.error(f"Error loading pattern file {file_path}: {e}")
    
    def _create_pattern_config(self, pattern_dict: Dict[str, Any]) -> PatternConfig:
        """Create a PatternConfig from a dictionary."""
        config = PatternConfig(
            name=pattern_dict.get('name', 'unnamed'),
            pattern=pattern_dict.get('pattern', ''),
            flags=pattern_dict.get('flags', []),
            groups=pattern_dict.get('groups', {}),
            confidence=pattern_dict.get('confidence', 0.95)
        )
        
        # Set context window
        if 'context_window' in pattern_dict:
            config.context_window = pattern_dict['context_window']
        else:
            config.context_window = CONTEXT_WINDOW.get('default', {'left': 50, 'right': 50})
        
        # Set optional fields
        for field in ['normalized', 'category', 'exclusion_patterns', 'required_context']:
            if field in pattern_dict:
                setattr(config, field, pattern_dict[field])
        
        # Store any additional metadata
        config.metadata = {k: v for k, v in pattern_dict.items() 
                          if k not in ['name', 'pattern', 'flags', 'groups', 
                                      'context_window', 'confidence', 'normalized',
                                      'category', 'exclusion_patterns', 'required_context']}
        
        return config
    
    def _get_regex_flags(self, flag_list: List[str]) -> int:
        """Convert string flags to regex flags."""
        flag_map = {
            'IGNORECASE': re.IGNORECASE,
            'MULTILINE': re.MULTILINE,
            'DOTALL': re.DOTALL,
            'VERBOSE': re.VERBOSE
        }
        
        flags = 0
        for flag_name in flag_list:
            if flag_name in flag_map:
                flags |= flag_map[flag_name]
        
        return flags
    
    def _load_exclusion_patterns(self, category: str, exclusion_data: Dict[str, Any]):
        """Load exclusion patterns for a category."""
        if 'patterns' in exclusion_data:
            exclusion_patterns = []
            exclusion_patterns_norm = []
            for pattern in exclusion_data['patterns']:
                try:
                    compiled = re.compile(pattern, re.IGNORECASE)
                    exclusion_patterns.append(compiled)
                    # Accent-insensitive normalized version
                    norm_pat = self._normalize_no_accents(pattern)
                    compiled_norm = re.compile(norm_pat, re.IGNORECASE)
                    exclusion_patterns_norm.append(compiled_norm)
                except re.error as e:
                    logger.error(f"Invalid exclusion pattern '{pattern}': {e}")
            
            # Store exclusion patterns
            if category not in self.compiled_patterns:
                self.compiled_patterns[category] = {}
            self.compiled_patterns[category]['_exclusions'] = exclusion_patterns
            self.compiled_patterns[category]['_exclusions_norm'] = exclusion_patterns_norm
    
    def extract(self, text: str, category: str = "medications", 
                section: Optional[str] = None,
                disease_context: Optional[str] = None) -> List[PatternMatch]:
        """
        Extract entities from text using regex patterns.
        
        Args:
            text: Text to extract from
            category: Pattern category (medications, laboratories, procedures)
            section: Optional section type for context
            disease_context: Optional disease context (HIV, CANCER, etc.)
            
        Returns:
            List of pattern matches with context
        """
        if not text:
            return []
        
        matches = []
        
        # Check main category patterns
        if category in self.compiled_patterns:
            matches.extend(self._extract_from_category(text, category))
        
        # Check disease-specific patterns if provided
        if disease_context:
            disease_category = f"disease_{disease_context.lower()}"
            if disease_category in self.compiled_patterns:
                matches.extend(self._extract_from_category(text, disease_category))
        
        # Filter by exclusion patterns
        matches = self._filter_exclusions(text, matches, category)
        
        # Sort by position
        matches.sort(key=lambda m: m.span[0])
        
        return matches
    
    def _extract_from_category(self, text: str, category: str) -> List[PatternMatch]:
        """Extract matches from a specific category."""
        matches = []
        
        for section_name, pattern_list in self.compiled_patterns[category].items():
            if section_name.startswith('_'):  # Skip special sections
                continue
                
            for compiled_pattern, config in pattern_list:
                for match in compiled_pattern.finditer(text):
                    pattern_match = self._create_pattern_match(
                        match, config, text, category, section_name
                    )
                    if pattern_match:
                        matches.append(pattern_match)
        
        return matches
    
    def _create_pattern_match(self, match: re.Match, config: PatternConfig, 
                             text: str, category: str, section: str) -> Optional[PatternMatch]:
        """Create a PatternMatch from a regex match."""
        # Extract matched text and span
        matched_text = match.group(0)
        span = (match.start(), match.end())
        
        # Extract named groups
        groups = {}
        for group_name, group_ref in config.groups.items():
            try:
                if isinstance(group_ref, str):
                    groups[group_name] = match.group(group_ref)
                elif isinstance(group_ref, int):
                    groups[group_name] = match.group(group_ref)
            except (IndexError, KeyError):
                pass
        
        # Extract context
        context, context_span = self._extract_context(
            text, span, config.context_window
        )
        
        # Check required context if specified
        if config.required_context:
            if not any(keyword in context.lower() for keyword in config.required_context):
                return None
        
        # Create pattern match
        return PatternMatch(
            pattern_name=f"{category}.{section}.{config.name}",
            text=matched_text,
            span=span,
            groups=groups,
            context=context,
            context_span=context_span,
            confidence=config.confidence,
            metadata={
                'category': category,
                'section': section,
                'normalized': config.normalized,
                'pattern_category': config.category,
                **config.metadata
            }
        )
    
    def _extract_context(self, text: str, span: Tuple[int, int], 
                        window: Dict[str, int]) -> Tuple[str, Tuple[int, int]]:
        """Extract context around a match."""
        left_chars = window.get('left', 50)
        right_chars = window.get('right', 50)
        
        # Calculate context boundaries
        start = max(0, span[0] - left_chars)
        end = min(len(text), span[1] + right_chars)
        
        # Extract context
        context = text[start:end]
        context_span = (start, end)
        
        return context, context_span
    
    def _filter_exclusions(self, text: str, matches: List[PatternMatch], 
                          category: str) -> List[PatternMatch]:
        """Filter matches based on exclusion patterns."""
        if category not in self.compiled_patterns:
            return matches
        
        exclusions = self.compiled_patterns[category].get('_exclusions', [])
        exclusions_norm = self.compiled_patterns[category].get('_exclusions_norm', [])
        if not exclusions:
            return matches
        
        # Precompute sentence spans once if we may need them
        sent_spans: Optional[List[Tuple[int, int]]] = None
        if self.exclusion_scope == "sentence":
            sent_spans = self._sentence_spans(text)

        filtered = []
        for match in matches:
            # Choose scope text for exclusion checks
            if self.exclusion_scope == "context":
                scope_start, scope_end = match.context_span
            elif self.exclusion_scope == "window":
                left = max(0, match.span[0] - int(self.exclusion_window.get("left", 50)))
                right = min(len(text), match.span[1] + int(self.exclusion_window.get("right", 50)))
                scope_start, scope_end = left, right
            elif self.exclusion_scope == "sentence" and sent_spans is not None:
                s_start, s_end = self._find_sentence(sent_spans, match.span)
                scope_start, scope_end = s_start, s_end
            else:
                scope_start, scope_end = match.context_span

            span_text = text[scope_start:scope_end]
            span_text_norm = self._normalize_no_accents(span_text)

            exclude = False
            for exclusion_pattern in exclusions:
                if exclusion_pattern.search(span_text):
                    exclude = True
                    break
            if not exclude and exclusions_norm:
                for exclusion_pattern in exclusions_norm:
                    if exclusion_pattern.search(span_text_norm):
                        exclude = True
                        break
             
            if not exclude:
                filtered.append(match)
        
        return filtered

    # ------------------
    # Helpers: sentences and normalization
    # ------------------
    def _sentence_spans(self, text: str) -> List[Tuple[int, int]]:
        spans: List[Tuple[int, int]] = []
        start = 0
        for m in self._sent_splitter.finditer(text):
            end = m.start() + 1
            if end > start:
                spans.append((start, end))
            start = m.end()
        if start < len(text):
            spans.append((start, len(text)))
        return spans

    @staticmethod
    def _find_sentence(sent_spans: List[Tuple[int, int]], target: Tuple[int, int]) -> Tuple[int, int]:
        for s in sent_spans:
            s0, s1 = s
            if (target[0] >= s0 and target[1] <= s1) or (max(0, min(target[1], s1) - max(target[0], s0)) > 0):
                return s
        return (0, len(sent_spans) and sent_spans[-1][1] or 0)

    @staticmethod
    def _normalize_no_accents(s: str) -> str:
        s = unicodedata.normalize("NFKD", s)
        s = "".join(ch for ch in s if not unicodedata.combining(ch))
        return s.lower()
    
    def extract_medications(self, text: str, section: Optional[str] = None, disease_context: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Extract medication information from text.
        
        Returns structured medication data with dose, route, frequency, etc.
        """
        matches = self.extract(text, "medications", section, disease_context)
        
        # Group matches by proximity to build complete medication info
        medications = self._group_medication_matches(matches)
        
        return medications
    
    def _group_medication_matches(self, matches: List[PatternMatch]) -> List[Dict[str, Any]]:
        """Group related medication matches into complete medication records."""
        if not matches:
            return []
        
        # Sort by position
        matches.sort(key=lambda m: m.span[0])
        
        medications = []
        current_med = {}
        last_end = -1
        max_gap = 50  # Maximum characters between related matches
        
        for match in matches:
            # Check if this match is close to the previous one
            if last_end >= 0 and match.span[0] - last_end > max_gap:
                # Save current medication if it has a drug name
                if 'drug' in current_med:
                    medications.append(current_med)
                current_med = {}
            
            # Extract medication attributes based on match metadata
            section = match.metadata.get('section', '')
            
            if section == 'drug_name':
                # If we already accumulated a medication and a new drug appears, flush previous
                if 'drug' in current_med:
                    medications.append(current_med)
                    current_med = {}
                current_med['drug'] = match.groups.get('drug', match.text)
                current_med['drug_span'] = match.span
                current_med['drug_category'] = match.metadata.get('category')
            
            elif section == 'dose':
                current_med['dose_value'] = match.groups.get('value')
                current_med['dose_unit'] = match.groups.get('unit')
                current_med['dose_span'] = match.span
            
            elif section == 'route':
                current_med['route'] = match.metadata.get('normalized', match.text)
                current_med['route_span'] = match.span
            
            elif section == 'frequency':
                freq_data = self._parse_frequency(match)
                current_med.update(freq_data)
                current_med['frequency_span'] = match.span
            
            elif section == 'duration':
                current_med['duration_value'] = match.groups.get('duration_value')
                current_med['duration_unit'] = match.groups.get('duration_unit')
                current_med['duration_span'] = match.span
            
            # Update context and confidence
            if 'context' not in current_med or len(match.context) > len(current_med.get('context', '')):
                current_med['context'] = match.context
            
            current_med['confidence'] = min(
                current_med.get('confidence', 1.0),
                match.confidence
            )
            
            last_end = match.span[1]
        
        # Don't forget the last medication
        if 'drug' in current_med:
            medications.append(current_med)
        
        return medications
    
    def _parse_frequency(self, match: PatternMatch) -> Dict[str, Any]:
        """Parse frequency information from a match."""
        freq_data = {}
        
        # Check for specific frequency patterns
        if 'interval_hours' in match.groups:
            hours = match.groups['interval_hours']
            freq_data['frequency_value'] = hours
            freq_data['frequency_unit'] = 'hours'
            freq_data['frequency_normalized'] = f"q{hours}h"
        
        elif 'times_per_day' in match.groups:
            times = match.groups['times_per_day']
            freq_data['frequency_value'] = times
            freq_data['frequency_unit'] = 'times_per_day'
            freq_data['frequency_normalized'] = f"{times}x/day"
        
        elif 'abbreviation' in match.groups:
            abbrev = match.groups['abbreviation'].upper()
            mapping = match.metadata.get('mapping', {})
            freq_data['frequency_abbreviation'] = abbrev
            freq_data['frequency_normalized'] = mapping.get(abbrev, abbrev)
        
        elif 'moment' in match.groups:
            moment = match.groups['moment']
            freq_data['frequency_moment'] = moment
            freq_data['frequency_normalized'] = f"daily_{moment}"
        
        else:
            freq_data['frequency_text'] = match.text
            freq_data['frequency_normalized'] = match.metadata.get('normalized', match.text)
        
        return freq_data
    
    def extract_laboratories(self, text: str, section: Optional[str] = None, disease_context: Optional[str] = None) -> List[Dict[str, Any]]:
        """Extract laboratory test information from text."""
        matches = self.extract(text, "laboratories", section, disease_context)
        
        # Group matches to build complete lab results
        labs = self._group_laboratory_matches(matches, text)
        
        return labs
    
    def _group_laboratory_matches(self, matches: List[PatternMatch], text: str) -> List[Dict[str, Any]]:
        """Group related laboratory matches into complete lab records."""
        if not matches:
            return []
        
        matches.sort(key=lambda m: m.span[0])
        
        labs = []
        current_lab = {}
        last_end = -1
        max_gap = 120  # Allow larger gaps between test name and value within the same context

        # Compute sentence spans and pre-index test_names by sentence
        sent_spans = self._sentence_spans(text)
        def _sent_idx(span: Tuple[int, int]) -> int:
            for i, (s0, s1) in enumerate(sent_spans):
                if (span[0] >= s0 and span[1] <= s1) or (max(0, min(span[1], s1) - max(span[0], s0)) > 0):
                    return i
            return -1

        test_names_by_sentence: Dict[int, List[PatternMatch]] = {}
        for m in matches:
            if m.metadata.get('section', '') == 'test_names':
                idx = _sent_idx(m.span)
                test_names_by_sentence.setdefault(idx, []).append(m)

        UNIT_TOKENS = {"mg", "g", "mcg", "mmol", "mmol/l", "mg/dl", "%", "µmol/l", "u/l", "iu/l", "ml/min"}

        def _infer_test_name_from_context(ctx: str) -> Optional[str]:
            # Pick the last uppercase/digit token (>=2 chars) as a heuristic test name (captures CD4, PSA, etc.)
            m = list(re.finditer(r"\b([A-ZÁÉÍÓÚÑ0-9][A-ZÁÉÍÓÚÑ0-9]{1,})\b", ctx))
            if not m:
                return None
            return m[-1].group(1)
        
        for match in matches:
            # Flush if we are starting a new distant block
            if last_end >= 0 and match.span[0] - last_end > max_gap:
                if 'test_name' in current_lab or 'value' in current_lab:
                    labs.append(current_lab)
                current_lab = {}
            
            section = match.metadata.get('section', '')
            
            if section == 'test_names':
                # If we already accumulated a lab (has a name or a value), start a new one before setting new test_name
                if current_lab.get('test_name') or current_lab.get('value'):
                    labs.append(current_lab)
                    current_lab = {}
                tn = match.groups.get('test_name', match.text)
                tn_l = (tn or '').strip().lower()
                if tn_l in UNIT_TOKENS:
                    # Ignore unit-like tokens miscaptured as test name
                    pass
                else:
                    current_lab['test_name'] = tn
                current_lab['test_span'] = match.span
                current_lab['loinc_candidates'] = match.metadata.get('loinc_candidates', [])
            
            elif section == 'values':
                current_lab['value'] = match.groups.get('value')
                current_lab['unit'] = match.groups.get('unit')
                current_lab['value_span'] = match.span
                
                # Handle special value types
                if 'operator' in match.groups:
                    current_lab['operator'] = match.groups['operator']
                if 'qualitative_result' in match.groups:
                    current_lab['qualitative_result'] = match.groups['qualitative_result']
 
                # If test_name missing, try to infer from context and sentence-scoped names
                if 'test_name' not in current_lab:
                    # 1) Try sentence-scoped test_names
                    sidx = _sent_idx(match.span)
                    cand_names = test_names_by_sentence.get(sidx, [])
                    if cand_names:
                        # Pick closest by span distance
                        closest = min(cand_names, key=lambda tm: abs((tm.span[0] + tm.span[1])//2 - (match.span[0] + match.span[1])//2))
                        tn = closest.groups.get('test_name', closest.text)
                        if tn:
                            current_lab['test_name'] = tn
                            current_lab['test_span'] = closest.span
                            current_lab['loinc_candidates'] = closest.metadata.get('loinc_candidates', [])
                    # 2) Fallback: infer from context
                    if 'test_name' not in current_lab:
                        inferred = _infer_test_name_from_context(match.context)
                        if inferred:
                            current_lab['test_name'] = inferred
             
            elif section == 'reference_ranges':
                current_lab['reference_min'] = match.groups.get('ref_min')
                current_lab['reference_max'] = match.groups.get('ref_max')
                current_lab['reference_unit'] = match.groups.get('ref_unit')
            
            current_lab['context'] = match.context
            current_lab['confidence'] = min(
                current_lab.get('confidence', 1.0),
                match.confidence
            )
            
            last_end = match.span[1]
        
        if 'test_name' in current_lab or 'value' in current_lab:
            labs.append(current_lab)
        
        return labs

    def extract_diagnoses(self, text: str, section: Optional[str] = None) -> List[Dict[str, Any]]:
        matches = self.extract(text, "diagnoses", section, disease_context=None)
        diags: List[Dict[str, Any]] = []
        for m in matches:
            name = m.groups.get("dx_name", m.text)
            diags.append(AttrDict({
                "dx_name": name,
                "dx_span": m.span,
                "context": m.context,
                "text": m.text,
                "match_text": m.text,
                "confidence": m.confidence,
            }))
        return diags

    def extract_procedures(self, text: str, section: Optional[str] = None) -> List[Dict[str, Any]]:
        matches = self.extract(text, "procedures", section, disease_context=None)
        procs: List[Dict[str, Any]] = []
        for m in matches:
            name = m.groups.get("proc_name", m.text)
            procs.append(AttrDict({
                "proc_name": name,
                "proc_span": m.span,
                "context": m.context,
                "text": m.text,
                "match_text": m.text,
                "confidence": m.confidence,
            }))
        return procs


class AttrDict(dict):
    def __getattr__(self, item):
        return self.get(item)
    def __setattr__(self, key, value):
        self[key] = value
