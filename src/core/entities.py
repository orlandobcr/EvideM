"""
Core domain entities for the clinical evidence extraction system.
"""
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Dict, List, Optional, Tuple, Any
from enum import Enum


class EventType(Enum):
    """Types of clinical events that can be extracted."""
    MEDICATION = "medication_administration"
    LAB_ORDER = "lab_order"
    LAB_RESULT = "lab_result"
    PROCEDURE = "procedure"
    # FHIR-aligned external event type for diagnoses
    CONDITION = "condition"
    # Deprecated: prefer CONDITION for external/public usage
    DIAGNOSIS = "diagnosis"
    VITAL_SIGN = "vital_sign"
    ENCOUNTER = "encounter"


class TemporalGranularity(Enum):
    """Granularity of temporal expressions."""
    YEAR = "year"
    MONTH = "month"
    DAY = "day"
    HOUR = "hour"
    MINUTE = "minute"


class ExtractionMethod(Enum):
    """Method used to extract the entity."""
    REGEX = "regex"
    NLP = "nlp"
    HYBRID = "hybrid"


@dataclass(frozen=True)
class TextSpan:
    """Represents a span of text with its position."""
    start: int
    end: int
    text: str
    
    @property
    def length(self) -> int:
        return self.end - self.start


@dataclass(frozen=True)
class Evidence:
    """Evidence for an extracted entity."""
    text: str
    section: str
    span: Tuple[int, int]
    context: str
    extraction_method: ExtractionMethod
    source_document: Optional[str] = None
    page_number: Optional[int] = None


@dataclass
class TemporalInfo:
    """Temporal information for an event."""
    value: Optional[date] = None
    period_start: Optional[date] = None
    period_end: Optional[date] = None
    granularity: TemporalGranularity = TemporalGranularity.DAY
    is_relative: bool = False
    anchor_event: Optional[str] = None
    raw_text: Optional[str] = None


@dataclass
class ClinicalCode:
    """Represents a clinical code from a standard terminology."""
    system: str  # "ATC", "ICD10", "LOINC", "SNOMED"
    code: str
    display: str
    version: Optional[str] = None


@dataclass
class ClinicalEvent:
    """Represents a clinical event extracted from text."""
    event_id: str
    event_type: EventType
    attributes: Dict[str, Any]
    raw_text: str
    normalized_codes: Dict[str, ClinicalCode] = field(default_factory=dict)
    temporal: Optional[TemporalInfo] = None
    evidence: Optional[Evidence] = None
    confidence: float = 0.0
    provenance: List[Dict[str, Any]] = field(default_factory=list)
    
    def add_code(self, system: str, code: ClinicalCode):
        """Add a normalized code to the event."""
        self.normalized_codes[system] = code
    
    def add_provenance(self, engine: str, confidence: float, details: Optional[Dict] = None):
        """Add provenance information."""
        prov = {"engine": engine, "confidence": confidence}
        if details:
            prov.update(details)
        self.provenance.append(prov)


@dataclass
class Patient:
    """Patient information relevant for extraction and validation."""
    patient_id: str
    gender: Optional[str] = None  # "M", "F"
    birth_date: Optional[date] = None
    disease_type: Optional[str] = None  # Canonical codes e.g., "VIH", "CANCER", "ERC", "ARTRITIS"
    
    @property
    def age(self) -> Optional[int]:
        """Calculate patient age if birth date is available."""
        if self.birth_date:
            today = date.today()
            return today.year - self.birth_date.year - (
                (today.month, today.day) < (self.birth_date.month, self.birth_date.day)
            )
        return None


@dataclass
class Document:
    """Represents a clinical document to be processed."""
    document_id: str
    patient: Patient
    document_type: str
    document_date: date
    text: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    sections: Dict[str, 'TextSection'] = field(default_factory=dict)


@dataclass
class TextSection:
    """Represents a section within a clinical document."""
    name: str
    type: str  # "anamnesis", "medicacion", "laboratorio", etc.
    start: int
    end: int
    text: str
    
    @property
    def length(self) -> int:
        return self.end - self.start


@dataclass
class ExtractionResult:
    """Result of the extraction process."""
    patient_id: str
    document_id: str
    events: List[ClinicalEvent]
    validation_issues: List['ValidationIssue'] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    processing_time: Optional[float] = None
    version: Optional[Dict[str, str]] = None


@dataclass
class ValidationIssue:
    """Represents a validation issue found during processing."""
    severity: str  # "error", "warning", "info"
    rule_name: str
    description: str
    affected_events: List[str] = field(default_factory=list)
    suggestion: Optional[str] = None
