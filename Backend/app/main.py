from contextlib import asynccontextmanager
from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database import engine, Base, SessionLocal, ensure_schema_compatible
from app.core.seed import seed_development_data
from app.api.v1.router import api_router
from app.schemas.health import HealthResponse
from app.services.health_service import health_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.APP_ENV != "test":
        # Ensure database schema is created and cleanly upgraded
        Base.metadata.create_all(bind=engine)
        ensure_schema_compatible(engine)

        # Seed baseline development data if in development mode
        if settings.APP_ENV == "development":
            with SessionLocal() as db:
                seed_development_data(db)

        # Start timezone-aware in-app reminder scheduler
        if settings.SCHEDULER_ENABLED:
            from app.services.reminder_service import reminder_service
            reminder_service.start_scheduler()

    yield

    if settings.APP_ENV != "test":
        from app.services.reminder_service import reminder_service
        reminder_service.shutdown_scheduler()


app = FastAPI(
    title=settings.APP_NAME,
    description="FastAPI Backend Foundation for Senior Sathi - Advanced Healthcare Standard Ecosystem",
    version=settings.APP_VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
    lifespan=lifespan,
)

# Configure CORS using environment settings
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-TTS-Engine"],
)

# Mount API v1 router
app.include_router(api_router, prefix=settings.API_V1_PREFIX)


@app.get("/", tags=["System"])
def root():
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.APP_ENV,
        "docsUrl": "/docs",
        "healthEndpoint": "/health",
        "apiV1HealthEndpoint": f"{settings.API_V1_PREFIX}/health",
    }


@app.get("/health", response_model=HealthResponse, status_code=status.HTTP_200_OK, tags=["System"])
def health():
    """Root liveness and health probe."""
    return health_service.get_quick_health()
