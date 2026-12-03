import asyncio
from datetime import datetime, timezone

from fastapi import APIRouter, Depends

from app.config import AWS_REGIONS, Settings, get_settings
from app.schemas import (
    AWSRegionInfo,
    AppSettingsPayload,
    AppSettingsUpdate,
    DiagnosticsResponse,
    ResearchDepth,
)
from app.services.aws.bedrock_service import bedrock_service
from app.services.aws.iam_service import iam_config_service
from app.services.aws.rds_service import rds_config_service
from app.services.aws.s3_service import s3_storage_service
from app.services.image_service import image_retrieval_service
from app.services.source_providers import source_manager
from app.services.storage import get_region_name, get_repository

router = APIRouter(prefix="/api", tags=["settings"])


def _build_settings_payload(settings: Settings) -> AppSettingsPayload:
    repo = get_repository(settings)
    prefs = repo.get_preferences(settings)
    region_code = str(prefs.get("selected_aws_region") or settings.aws_region)
    ai_provider = str(prefs.get("ai_provider") or settings.ai_mode)
    bedrock_state = bedrock_service.check_status(
        region=region_code,
        model_id=settings.bedrock_model_id,
        ai_mode=ai_provider,
    )
    s3_state = s3_storage_service.get_status(settings.aws_s3_bucket, region_code)
    rds_state = rds_config_service.get_status(settings.aws_rds_host, region_code)

    return AppSettingsPayload(
        selected_aws_region=region_code,
        aws_region_name=get_region_name(region_code),
        aws_region_verified=False,
        ai_provider="bedrock" if ai_provider == "bedrock" else "mock",
        ai_mode="bedrock" if ai_provider == "bedrock" else "mock",
        bedrock_model_id=settings.bedrock_model_id,
        bedrock_connected=bedrock_state.connected,
        bedrock_status_label=bedrock_state.label,
        default_depth=ResearchDepth(str(prefs.get("default_depth") or ResearchDepth.standard.value)),
        enable_web_sources=bool(prefs.get("enable_web_sources", settings.enable_web_sources)),
        enable_wikimedia_images=bool(
            prefs.get("enable_wikimedia_images", settings.enable_wikimedia_images)
        ),
        tavily_configured=bool(settings.tavily_api_key.strip()),
        s3_configured=s3_state.configured,
        rds_configured=rds_state.configured,
        theme="abyss" if prefs.get("theme") == "abyss" else "midnight",
        available_regions=[AWSRegionInfo(**region) for region in AWS_REGIONS],
    )


@router.get("/settings", response_model=AppSettingsPayload)
def read_settings(settings: Settings = Depends(get_settings)) -> AppSettingsPayload:
    """Return persisted application preferences and non-secret backend settings."""
    return _build_settings_payload(settings)


@router.put("/settings", response_model=AppSettingsPayload)
def update_settings(
    payload: AppSettingsUpdate,
    settings: Settings = Depends(get_settings),
) -> AppSettingsPayload:
    """Persist updated region, provider, research, and theme preferences."""
    repo = get_repository(settings)
    updates = payload.model_dump(exclude_none=True)
    if "default_depth" in updates and isinstance(updates["default_depth"], ResearchDepth):
        updates["default_depth"] = updates["default_depth"].value
    repo.update_preferences(updates, settings)
    return _build_settings_payload(settings)


@router.post("/diagnostics/check", response_model=DiagnosticsResponse)
async def run_diagnostics(settings: Settings = Depends(get_settings)) -> DiagnosticsResponse:
    """Check storage, AWS readiness modules, and external Wikipedia/Wikimedia reachability."""
    repo = get_repository(settings)
    prefs = repo.get_preferences(settings)
    region_code = str(prefs.get("selected_aws_region") or settings.aws_region)
    ai_provider = str(prefs.get("ai_provider") or settings.ai_mode)

    iam_status = iam_config_service.inspect_local_credentials()
    bedrock_state = bedrock_service.check_status(
        region=region_code,
        model_id=settings.bedrock_model_id,
        ai_mode=ai_provider,
    )
    s3_state = s3_storage_service.get_status(settings.aws_s3_bucket, region_code)
    rds_state = rds_config_service.get_status(settings.aws_rds_host, region_code)

    wiki_ok, commons_ok = await asyncio.gather(
        source_manager.wikipedia.check_reachable(),
        image_retrieval_service.check_reachable(),
    )

    return DiagnosticsResponse(
        checked_at=datetime.now(timezone.utc),
        backend_online=True,
        storage_ok=repo.health_check(),
        storage_engine="sqlite",
        selected_aws_region=region_code,
        aws_region_verified=False,
        aws_iam_status=iam_status.detail,
        bedrock_status=f"{bedrock_state.label}: {bedrock_state.detail}",
        s3_status=s3_state.detail,
        rds_status=rds_state.detail,
        tavily_configured=bool(settings.tavily_api_key.strip()),
        wikipedia_reachable=wiki_ok,
        wikimedia_reachable=commons_ok,
    )
