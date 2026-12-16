from typing import Optional
from fastapi import APIRouter, HTTPException, Query, status
from fastapi.responses import JSONResponse

from app.models.application import (
    ApplicationCreate,
    ApplicationListResponse,
    ApplicationDetailResponse,
    DecisionRequest,
    DecisionResponse,
    DocumentUploadRequest,
    DocumentUploadResponse,
    ProblemDetail
)
from app.services.application_service import ApplicationService

router = APIRouter(prefix="/api/v1/applications", tags=["Applications"])

@router.get(
    "",
    response_model=ApplicationListResponse,
    summary="List, search, filter, and sort loan applications (REQ-F-001, AC-1)"
)
def list_applications(
    status: Optional[str] = Query(None, description="Filter by status (e.g. Auto-Approved, Under Review, Pending Documents, Rejected)"),
    risk_tier: Optional[str] = Query(None, description="Filter by risk tier (e.g. Tier A, Tier B, Tier C, Tier D)"),
    search: Optional[str] = Query(None, description="Search by applicant name, ID, or SSN"),
    sort_by: Optional[str] = Query("created_at", description="Sort by submission_date, loan_amount, credit_score, dti"),
    order: Optional[str] = Query("desc", description="Sort direction: asc or desc")
):
    result = ApplicationService.list_applications(
        status=status,
        risk_tier=risk_tier,
        search=search,
        sort_by=sort_by,
        order=order
    )
    return result

@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    summary="Submit multi-step borrower loan application and execute automated decision engine (REQ-F-004, REQ-B-007, AC-4)"
)
def create_application(payload: ApplicationCreate):
    try:
        created = ApplicationService.create_application(payload.model_dump())
        return created
    except Exception as e:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content=ProblemDetail(
                title="Bad Request",
                status=400,
                detail=f"Failed to submit application: {str(e)}"
            ).model_dump()
        )

@router.get(
    "/{application_id}",
    response_model=ApplicationDetailResponse,
    summary="Retrieve application review and credit risk dossier (REQ-F-002, REQ-F-005, AC-2, AC-5)"
)
def get_application_dossier(application_id: str):
    app_data = ApplicationService.get_application_by_id(application_id)
    if not app_data:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content=ProblemDetail(
                title="Not Found",
                status=404,
                detail=f"Loan application '{application_id}' does not exist"
            ).model_dump()
        )
    return app_data

@router.post(
    "/{application_id}/decision",
    response_model=DecisionResponse,
    summary="Submit underwriter decision or manual override with mandatory rationale notes (REQ-F-003, AC-3)"
)
def submit_underwriter_decision(application_id: str, payload: DecisionRequest):
    if not payload.rationale or len(payload.rationale.strip()) < 3:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content=ProblemDetail(
                title="Validation Error",
                status=400,
                detail="Mandatory underwriter rationale notes are required for all decision actions"
            ).model_dump()
        )

    updated = ApplicationService.update_decision(application_id, payload.model_dump())
    if not updated:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content=ProblemDetail(
                title="Not Found",
                status=404,
                detail=f"Loan application '{application_id}' not found for decisioning"
            ).model_dump()
        )
    return updated

@router.post(
    "/{application_id}/documents",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload applicant verification documents with automated OCR extraction (REQ-F-004, REQ-B-008)"
)
def upload_application_document(application_id: str, payload: DocumentUploadRequest):
    app_data = ApplicationService.get_application_by_id(application_id)
    if not app_data:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content=ProblemDetail(
                title="Not Found",
                status=404,
                detail=f"Loan application '{application_id}' not found"
            ).model_dump()
        )

    doc_result = ApplicationService.upload_document(application_id, payload.model_dump())
    return doc_result
