from datetime import datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.config import VALID_AWS_REGION_CODES


class ResearchDepth(str, Enum):
    """Controls how thorough the research summary and citations should be."""

    quick = "quick"
    standard = "standard"
    deep = "deep"


class ResearchProfile(str, Enum):
    """Specialized researcher perspective tailoring synthesis depth and focus."""

    general = "general"
    phd_academic = "phd_academic"
    cloud_architect = "cloud_architect"
    ml_engineer = "ml_engineer"
    security_analyst = "security_analyst"
    student_beginner = "student_beginner"


RESEARCH_PROFILE_LABELS: dict[str, str] = {
    "general": "General / Practitioner",
    "phd_academic": "PhD / Academic Researcher",
    "cloud_architect": "Cloud & AWS Architect",
    "ml_engineer": "AI / ML Engineer",
    "security_analyst": "Security & Governance Analyst",
    "student_beginner": "Student / Learner",
}


class ResearchRequest(BaseModel):
    """Incoming payload for generating a research brief."""

    question: str = Field(
        ...,
        min_length=5,
        max_length=500,
        description="The research question or topic to investigate.",
    )
    depth: ResearchDepth = Field(
        default=ResearchDepth.standard,
        description="Depth level: quick, standard, or deep.",
    )
    research_profile: ResearchProfile = Field(
        default=ResearchProfile.general,
        description="Target researcher persona such as PhD Academic, Cloud Architect, or Student.",
    )
    aws_region: str | None = Field(
        default=None,
        description="Optional AWS region override for target metadata.",
    )

    @field_validator("question")
    @classmethod
    def validate_question(cls, value: str) -> str:
        """Trim surrounding whitespace and ensure meaningful length."""
        cleaned = " ".join(value.split())
        if len(cleaned) < 5:
            raise ValueError("Research question must be at least 5 characters long.")
        return cleaned

    @field_validator("aws_region")
    @classmethod
    def validate_region(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if cleaned and cleaned not in VALID_AWS_REGION_CODES:
            raise ValueError(f"Unsupported AWS region '{cleaned}'.")
        return cleaned or None


class CitedFinding(BaseModel):
    """A key finding linked to supporting numbered source citations."""

    text: str
    citation_numbers: list[int] = Field(default_factory=list)


class ConceptItem(BaseModel):
    """An important technical or domain concept explained concisely."""

    term: str
    definition: str
    citation_numbers: list[int] = Field(default_factory=list)


class ArchitectureOverview(BaseModel):
    """Structured technical architecture breakdown."""

    overview: str
    layers: list[str] = Field(default_factory=list)
    data_flow: str


class AdvantagesLimitations(BaseModel):
    """Balanced assessment of benefits and constraints."""

    advantages: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class ImageReference(BaseModel):
    """Real visual reference retrieved from an external image provider."""

    id: str
    title: str
    thumbnail_url: str
    original_url: str
    page_url: str
    source: str
    attribution: str
    license: str = "See Wikimedia Commons page"
    width: int | None = None
    height: int | None = None


class SourceCitation(BaseModel):
    """A single numbered reference source supporting the research brief."""

    id: str
    citation_number: int = Field(..., ge=1)
    title: str
    url: str
    publisher: str
    published_date: str | None = None
    source_type: Literal["web", "encyclopedia", "simulated_mock"] = "simulated_mock"
    is_simulated: bool = True
    relevance_score: float = Field(..., ge=0.0, le=1.0)
    snippet: str


class FurtherReadingItem(BaseModel):
    """Suggested next topic or external reference for deeper exploration."""

    title: str
    reason: str
    url: str | None = None
    is_simulated: bool = False


class ResearchPaper(BaseModel):
    """Published academic or preprint research paper retrieved from OpenAlex / arXiv."""

    id: str
    title: str
    authors: list[str] = Field(default_factory=list)
    publication_year: int | None = None
    venue: str
    abstract_excerpt: str
    url: str
    pdf_url: str | None = None
    cited_by_count: int | None = None
    provider: Literal["OpenAlex", "arXiv"] = "OpenAlex"


class PaperSearchResponse(BaseModel):
    """Response for standalone academic paper search in the PhD & Academic Hub."""

    topic: str
    papers: list[ResearchPaper] = Field(default_factory=list)
    status: Literal["loaded", "empty", "error", "disabled"]
    message: str


class FollowUpMessage(BaseModel):
    """Single turn in a continuous conversational research thread."""

    id: str
    role: Literal["user", "assistant"]
    content: str
    citation_numbers: list[int] = Field(default_factory=list)
    created_at: datetime


class FollowUpRequest(BaseModel):
    """Follow-up question appended to an existing research brief."""

    message: str = Field(..., min_length=2, max_length=500)

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if len(cleaned) < 2:
            raise ValueError("Follow-up message must be at least 2 characters long.")
        return cleaned


class GlossaryRequest(BaseModel):
    """Term lookup request for the corner Concept Explainer Bot."""

    term: str = Field(..., min_length=1, max_length=120)
    context_question: str | None = None

    @field_validator("term")
    @classmethod
    def validate_term(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if not cleaned:
            raise ValueError("Please enter a term or concept to explain.")
        return cleaned


class GlossaryResponse(BaseModel):
    """Plain-English explanation returned by the Concept Explainer Bot."""

    term: str
    explanation: str
    example: str | None = None
    related_terms: list[str] = Field(default_factory=list)
    source_label: str
    source_url: str | None = None


class ResearchResponse(BaseModel):
    """Complete enterprise research report with papers and continuous follow-ups."""

    id: str
    question: str
    depth: ResearchDepth
    research_profile: str = "general"
    mode: Literal["mock", "bedrock"]
    ai_provider: str
    source_provider: str
    aws_region: str
    aws_region_verified: bool = False
    model_id: str
    is_simulated_ai: bool = True
    is_saved: bool = False
    executive_summary: str
    summary: str
    key_findings: list[CitedFinding]
    detailed_explanation: str
    technical_architecture: ArchitectureOverview
    important_concepts: list[ConceptItem]
    advantages_and_limitations: AdvantagesLimitations
    practical_applications: list[str]
    images: list[ImageReference] = Field(default_factory=list)
    image_status: Literal["loaded", "empty", "error", "disabled"] = "empty"
    image_message: str = ""
    academic_papers: list[ResearchPaper] = Field(default_factory=list)
    paper_status: Literal["loaded", "empty", "error", "disabled"] = "empty"
    paper_message: str = ""
    sources: list[SourceCitation]
    further_reading: list[FurtherReadingItem]
    recommended_next_steps: list[str]
    follow_up_messages: list[FollowUpMessage] = Field(default_factory=list)
    generated_at: datetime
    latency_ms: int


class ResearchHistoryResponse(BaseModel):
    """List of persisted research reports."""

    items: list[ResearchResponse]
    total: int


class SaveToggleRequest(BaseModel):
    """Request body for saving or unsaving a research report."""

    saved: bool = True


class AWSRegionInfo(BaseModel):
    """Selectable AWS region descriptor."""

    code: str
    name: str


class AppSettingsPayload(BaseModel):
    """Persisted application preferences and non-secret backend configuration."""

    selected_aws_region: str
    aws_region_name: str
    aws_region_verified: bool = False
    ai_provider: Literal["mock", "bedrock"] = "mock"
    ai_mode: Literal["mock", "bedrock"] = "mock"
    bedrock_model_id: str
    bedrock_connected: bool = False
    bedrock_status_label: str = "Mock Mode (AWS Bedrock Not Configured)"
    default_depth: ResearchDepth = ResearchDepth.standard
    enable_web_sources: bool = True
    enable_wikimedia_images: bool = True
    tavily_configured: bool = False
    s3_configured: bool = False
    rds_configured: bool = False
    theme: Literal["midnight", "abyss"] = "midnight"
    available_regions: list[AWSRegionInfo] = Field(default_factory=list)


class AppSettingsUpdate(BaseModel):
    """Partial update for persisted application preferences."""

    selected_aws_region: str | None = None
    ai_provider: Literal["mock", "bedrock"] | None = None
    default_depth: ResearchDepth | None = None
    enable_web_sources: bool | None = None
    enable_wikimedia_images: bool | None = None
    theme: Literal["midnight", "abyss"] | None = None

    @field_validator("selected_aws_region")
    @classmethod
    def validate_selected_region(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if cleaned not in VALID_AWS_REGION_CODES:
            raise ValueError(f"Unsupported AWS region '{cleaned}'.")
        return cleaned


class HealthResponse(BaseModel):
    """Detailed health check status returned by the API."""

    status: Literal["ok"]
    service: str
    version: str
    ai_mode: Literal["mock", "bedrock"]
    ai_provider: str
    selected_aws_region: str
    aws_region: str
    aws_region_name: str
    aws_region_verified: bool = False
    bedrock_connected: bool = False
    bedrock_status: Literal[
        "Mock Mode",
        "AWS Bedrock Connected",
        "AWS Bedrock Not Configured",
    ] = "Mock Mode"
    bedrock_model_id: str
    tavily_configured: bool = False
    storage_engine: str = "sqlite"
    timestamp: datetime


class DiagnosticsResponse(BaseModel):
    """Live diagnostics across backend, storage, external providers, and AWS readiness."""

    checked_at: datetime
    backend_online: bool
    storage_ok: bool
    storage_engine: str
    selected_aws_region: str
    aws_region_verified: bool
    aws_iam_status: str
    bedrock_status: str
    s3_status: str
    rds_status: str
    tavily_configured: bool
    wikipedia_reachable: bool | None = None
    wikimedia_reachable: bool | None = None


class SourceLibraryItem(BaseModel):
    """Aggregated source entry across persisted research history."""

    title: str
    url: str
    publisher: str
    published_date: str | None = None
    source_type: Literal["web", "encyclopedia", "simulated_mock"]
    is_simulated: bool
    snippet: str
    referenced_in_count: int
    last_seen_at: datetime


class SourcesLibraryResponse(BaseModel):
    """Collection of unique sources collected across research sessions."""

    items: list[SourceLibraryItem]
    total: int


class OverviewStatsResponse(BaseModel):
    """High-level metrics for the enterprise Overview dashboard."""

    total_researches: int
    saved_researches: int
    unique_sources: int
    verified_sources: int
    total_images: int
    active_mode: str
    selected_aws_region: str
    aws_region_verified: bool
    recent_items: list[ResearchResponse]
