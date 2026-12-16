from fastapi import APIRouter
from app.models.application import AnalyticsMetricsResponse
from app.services.application_service import ApplicationService

router = APIRouter(prefix="/api/v1/analytics", tags=["Analytics"])

@router.get(
    "/metrics",
    response_model=AnalyticsMetricsResponse,
    summary="Retrieve operations and risk analytics metrics (REQ-F-006, AC-6)"
)
def get_analytics_metrics():
    return ApplicationService.get_analytics_metrics()
