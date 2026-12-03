from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import Response

from app.config import Settings, get_settings
from app.schemas import (
    FollowUpRequest,
    GlossaryRequest,
    GlossaryResponse,
    HealthResponse,
    OverviewStatsResponse,
    PaperSearchResponse,
    ResearchHistoryResponse,
    ResearchRequest,
    ResearchResponse,
    SaveToggleRequest,
    SourcesLibraryResponse,
)
from app.services.aws.bedrock_service import bedrock_service
from app.services.export_service import (
    export_docx_bytes,
    export_pdf_bytes,
    export_xlsx_bytes,
    safe_filename_slug,
)
from app.services.glossary_service import glossary_service
from app.services.paper_provider import paper_provider
from app.services.research_service import research_service
from app.services.storage import get_region_name, get_repository

router = APIRouter(prefix="/api", tags=["research"])


@router.get("/health", response_model=HealthResponse)
def health_check(settings: Settings = Depends(get_settings)) -> HealthResponse:
    """Verify the FastAPI server is running and report current non-secret configuration."""
    repo = get_repository(settings)
    prefs = repo.get_preferences(settings)
    region_code = str(prefs.get("selected_aws_region") or settings.aws_region)
    ai_provider = str(prefs.get("ai_provider") or settings.ai_mode)
    bedrock_state = bedrock_service.check_status(
        region=region_code,
        model_id=settings.bedrock_model_id,
        ai_mode=ai_provider,
    )

    bedrock_label = (
        "AWS Bedrock Connected"
        if bedrock_state.connected
        else ("Mock Mode" if ai_provider == "mock" else "AWS Bedrock Not Configured")
    )

    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        ai_mode="bedrock" if ai_provider == "bedrock" else "mock",
        ai_provider=ai_provider,
        selected_aws_region=region_code,
        aws_region=region_code,
        aws_region_name=get_region_name(region_code),
        aws_region_verified=False,
        bedrock_connected=bedrock_state.connected,
        bedrock_status=bedrock_label,
        bedrock_model_id=settings.bedrock_model_id,
        tavily_configured=bool(settings.tavily_api_key.strip()),
        storage_engine="sqlite",
        timestamp=datetime.now(timezone.utc),
    )


@router.post("/research", response_model=ResearchResponse)
async def create_research(
    payload: ResearchRequest,
    settings: Settings = Depends(get_settings),
) -> ResearchResponse:
    """Generate a structured research brief with live sources, academic papers, and images."""
    try:
        return await research_service.generate_research(payload, settings=settings)
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc


@router.post("/research/{item_id}/follow-up", response_model=ResearchResponse)
def add_research_follow_up(
    item_id: str,
    payload: FollowUpRequest,
    settings: Settings = Depends(get_settings),
) -> ResearchResponse:
    """Continue an existing research brief with a follow-up question and grounded reply."""
    updated = research_service.add_follow_up(item_id, payload.message, settings=settings)
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Research item '{item_id}' was not found.",
        )
    return updated


@router.get("/research/{item_id}/export")
def export_research_report(
    item_id: str,
    format: Literal["pdf", "docx", "xlsx"] = Query(default="pdf"),
    settings: Settings = Depends(get_settings),
) -> Response:
    """Download a persisted research report in PDF, Word (.docx), or Excel (.xlsx) format."""
    repo = get_repository(settings)
    entry = repo.get_entry(item_id)
    if not entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Research item '{item_id}' was not found.",
        )

    slug = safe_filename_slug(entry.question)
    if format == "pdf":
        content = export_pdf_bytes(entry)
        media_type = "application/pdf"
        filename = f"{slug}.pdf"
    elif format == "docx":
        content = export_docx_bytes(entry)
        media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        filename = f"{slug}.docx"
    else:
        content = export_xlsx_bytes(entry)
        media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        filename = f"{slug}.xlsx"

    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/research/history", response_model=ResearchHistoryResponse)
def list_research_history(
    q: str = Query(default="", description="Optional search filter across questions and regions."),
    saved_only: bool = Query(default=False, description="When true, return only saved/bookmarked items."),
    settings: Settings = Depends(get_settings),
) -> ResearchHistoryResponse:
    """Return persisted research briefs ordered from newest to oldest."""
    repo = get_repository(settings)
    items = repo.list_entries(search=q, saved_only=saved_only)
    return ResearchHistoryResponse(items=items, total=len(items))


@router.get("/research/{item_id}", response_model=ResearchResponse)
def get_research_item(
    item_id: str,
    settings: Settings = Depends(get_settings),
) -> ResearchResponse:
    """Fetch a single persisted research brief by ID."""
    repo = get_repository(settings)
    entry = repo.get_entry(item_id)
    if not entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Research item '{item_id}' was not found.",
        )
    return entry


@router.patch("/research/history/{item_id}/save", response_model=ResearchResponse)
def toggle_save_research_item(
    item_id: str,
    payload: SaveToggleRequest,
    settings: Settings = Depends(get_settings),
) -> ResearchResponse:
    """Save or unsave a research brief in the persistent Saved Research library."""
    repo = get_repository(settings)
    updated = repo.set_saved(item_id, payload.saved)
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Research history item '{item_id}' was not found.",
        )
    return updated


@router.delete("/research/history/{item_id}")
def delete_research_history_item(
    item_id: str,
    settings: Settings = Depends(get_settings),
) -> dict[str, str]:
    """Delete one item from persisted research history."""
    repo = get_repository(settings)
    removed = repo.delete_entry(item_id)
    if not removed:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Research history item '{item_id}' was not found.",
        )
    return {"status": "deleted", "id": item_id}


@router.delete("/research/history")
def clear_research_history(
    saved_only: bool | None = Query(default=None),
    settings: Settings = Depends(get_settings),
) -> dict[str, int | str]:
    """Clear stored research history (optionally scoped by saved state)."""
    repo = get_repository(settings)
    cleared = repo.clear_entries(saved_only=saved_only)
    return {"status": "cleared", "removed_count": cleared}


@router.get("/papers/search", response_model=PaperSearchResponse)
async def search_academic_papers(
    topic: str = Query(..., min_length=2, max_length=200),
    limit: int = Query(default=8, ge=1, le=15),
    settings: Settings = Depends(get_settings),
) -> PaperSearchResponse:
    """Search real published research papers via OpenAlex and arXiv APIs."""
    repo = get_repository(settings)
    prefs = repo.get_preferences(settings)
    enabled = bool(prefs.get("enable_web_sources", settings.enable_web_sources))
    papers, status_code, message = await paper_provider.search_papers(
        topic=topic,
        limit=limit,
        enabled=enabled,
    )
    return PaperSearchResponse(topic=topic, papers=papers, status=status_code, message=message)


@router.post("/glossary/explain", response_model=GlossaryResponse)
async def explain_glossary_term(payload: GlossaryRequest) -> GlossaryResponse:
    """Explain an unfamiliar technical or academic term for the corner Concept Helper Bot."""
    return await glossary_service.explain(
        term=payload.term,
        context_question=payload.context_question,
    )


@router.get("/sources", response_model=SourcesLibraryResponse)
def list_sources_library(
    settings: Settings = Depends(get_settings),
) -> SourcesLibraryResponse:
    """Return unique aggregated sources across all persisted research queries."""
    repo = get_repository(settings)
    items = repo.list_sources_library()
    return SourcesLibraryResponse(items=items, total=len(items))


@router.get("/overview", response_model=OverviewStatsResponse)
def get_overview_stats(
    settings: Settings = Depends(get_settings),
) -> OverviewStatsResponse:
    """Return summary metrics and recent items for the enterprise Overview dashboard."""
    repo = get_repository(settings)
    entries = repo.list_entries()
    sources = repo.list_sources_library()
    prefs = repo.get_preferences(settings)
    region_code = str(prefs.get("selected_aws_region") or settings.aws_region)
    ai_provider = str(prefs.get("ai_provider") or settings.ai_mode)

    saved_count = sum(1 for item in entries if item.is_saved)
    verified_sources = sum(1 for src in sources if not src.is_simulated)
    total_images = sum(len(item.images) for item in entries)

    return OverviewStatsResponse(
        total_researches=len(entries),
        saved_researches=saved_count,
        unique_sources=len(sources),
        verified_sources=verified_sources,
        total_images=total_images,
        active_mode="Mock Mode" if ai_provider == "mock" else "Bedrock (Not Configured)",
        selected_aws_region=region_code,
        aws_region_verified=False,
        recent_items=entries[:5],
    )
