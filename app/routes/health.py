from datetime import datetime
from fastapi import APIRouter
from app.models.application import HealthResponse

router = APIRouter(tags=["Health"])

@router.get("/health", response_model=HealthResponse)
def health_probe():
    return HealthResponse(
        status="ok",
        service="automatic-loan-approval-system",
        version="1.0.0",
        timestamp=datetime.utcnow().isoformat()
    )
