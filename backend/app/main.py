import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.research import health_check, router as research_router
from app.api.settings import router as settings_router
from app.config import get_settings
from app.schemas import HealthResponse

logger = logging.getLogger(__name__)
settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Enterprise FastAPI backend for the AWS AI Research Assistant "
        "(Mock AI Mode by default, SQLite persistence, Wikimedia Commons images, "
        "Tavily/Wikipedia source retrieval, and AWS-ready service boundaries)."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Return a clean JSON error response for unexpected server failures."""
    logger.exception("Unhandled error on %s %s", request.method, request.url.path, exc_info=exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected internal server error occurred."},
    )


@app.get("/health", response_model=HealthResponse, tags=["health"])
def root_health_check() -> HealthResponse:
    """Convenience root health endpoint mirroring /api/health."""
    return health_check(settings=get_settings())


app.include_router(research_router)
app.include_router(settings_router)
