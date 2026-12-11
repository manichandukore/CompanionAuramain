from fastapi import APIRouter
from app.api.v1.endpoints import (
    auth,
    users,
    health,
    symptoms,
    checkins,
    health_routes,
    medications,
    reminders,
    reports,
    appointments,
    emergency,
    dashboard,
    analytics,
    chat,
    aura_routes,
)

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(users.router, prefix="/users", tags=["Users & Profiles"])
api_router.include_router(health.router, prefix="/health", tags=["Health & Diagnostics"])
api_router.include_router(symptoms.router)
api_router.include_router(checkins.router)
api_router.include_router(health_routes.router)
api_router.include_router(medications.router)
api_router.include_router(reminders.router)
api_router.include_router(reports.router)
api_router.include_router(appointments.router)
api_router.include_router(emergency.router)
api_router.include_router(dashboard.router)
api_router.include_router(analytics.router)
api_router.include_router(aura_routes.router, prefix="/aura", tags=["Aura Central Agent"])
api_router.include_router(chat.router)
