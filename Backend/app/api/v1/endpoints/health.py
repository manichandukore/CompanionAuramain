from fastapi import APIRouter, status
from app.schemas.health import SystemHealthResponse
from app.services.health_service import health_service

router = APIRouter()


@router.get("", response_model=SystemHealthResponse, status_code=status.HTTP_200_OK)
def api_v1_health():
    """API v1 System health check with database connectivity and dialect inspection."""
    return health_service.get_system_health()

