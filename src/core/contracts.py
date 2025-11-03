"""
Data contracts (DTOs) for the clinical evidence extraction API.
Uses Pydantic for validation and serialization.
"""
from datetime import date
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field, ConfigDict


class ExtractionRequest(BaseModel):
    """Request model for document extraction."""
    model_config = ConfigDict(extra='forbid')
    
    patient_id: str = Field(..., description="Patient identifier")
    episode_id: Optional[str] = Field(None, description="Episode identifier")
    document_id: str = Field(..., description="Document identifier")
    document_date: date = Field(..., description="Document creation date")
    document_type: str = Field(..., description="Type of document (e.g., 'nota_evolucion')")
    text: str = Field(..., description="Clinical text to process")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")
    disease_type: Optional[str] = Field(None, description="Disease context: HIV, CANCER, CKD, ARTHRITIS")


class EvidenceDTO(BaseModel):
    """Evidence information for an extracted entity."""
    text: str
    section: str
    span: tuple[int, int]
    context: str
    extraction_method: str
    confidence: float = Field(ge=0.0, le=1.0)


class TemporalInfoDTO(BaseModel):
    """Temporal information for an event."""
    value: Optional[date] = None
    period_start: Optional[date] = None
    period_end: Optional[date] = None
    granularity: str = "day"
    is_relative: bool = False
    raw_text: Optional[str] = None


class ClinicalEventDTO(BaseModel):
    """Clinical event in the extraction response."""
    event_id: str
    event_type: str
    attributes: Dict[str, Any]
    raw_text: str
    normalized_codes: Dict[str, str] = Field(default_factory=dict)
    temporal: Optional[TemporalInfoDTO] = None
    evidence: Optional[EvidenceDTO] = None
    confidence: float = Field(ge=0.0, le=1.0)
    provenance: List[Dict[str, Any]] = Field(default_factory=list)


class ValidationIssueDTO(BaseModel):
    """Validation issue in the response."""
    severity: str = Field(..., pattern="^(error|warning|info)$")
    rule_name: str
    description: str
    affected_events: List[str] = Field(default_factory=list)
    suggestion: Optional[str] = None


class ExtractionMetadata(BaseModel):
    """Metadata about the extraction process."""
    processing_time_ms: float
    extractor_version: Dict[str, str]
    total_events: int
    events_by_type: Dict[str, int]
    sections_detected: List[str]


class ExtractionResponse(BaseModel):
    """Response model for document extraction."""
    model_config = ConfigDict(extra='forbid')
    
    patient_id: str
    document_id: str
    episode_id: Optional[str] = None
    events: List[ClinicalEventDTO]
    validation_issues: List[ValidationIssueDTO] = Field(default_factory=list)
    metadata: ExtractionMetadata
    success: bool = True
    error_message: Optional[str] = None


class HealthCheckResponse(BaseModel):
    """Health check response."""
    status: str = Field(..., pattern="^(healthy|degraded|unhealthy)$")
    version: str
    models_loaded: Dict[str, bool]
    catalogs_loaded: Dict[str, bool]
    timestamp: str


class ExtractionStatusResponse(BaseModel):
    """Status of an extraction job."""
    job_id: str
    status: str = Field(..., pattern="^(pending|processing|completed|failed)$")
    progress: float = Field(ge=0.0, le=100.0)
    created_at: str
    updated_at: str
    result: Optional[ExtractionResponse] = None
    error: Optional[str] = None
