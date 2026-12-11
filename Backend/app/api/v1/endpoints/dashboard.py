from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.dashboard import DashboardSummaryResponse
from app.services.analytics_service import analytics_service

router = APIRouter(prefix="/dashboard", tags=["Senior Dashboard"])


@router.get(
    "/summary",
    response_model=DashboardSummaryResponse,
    summary="Get Aggregated Senior Dashboard Summary",
    description=(
        "Retrieve aggregated daily health status, today's check-in status, today's doses with next pending dose, "
        "active symptoms count, upcoming appointments, 7-day adherence & check-in rates, weekly trend chart data, "
        "recent vitals, and active SOS alerts."
    ),
)
def get_dashboard_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return analytics_service.get_dashboard_summary(db=db, user_id=current_user.id)

