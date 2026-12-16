from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

class HealthResponse(BaseModel):
    status: str = "ok"
    service: str = "automatic-loan-approval-system"
    version: str = "1.0.0"
    timestamp: Optional[str] = None

class ApplicationCreate(BaseModel):
    first_name: str = Field(..., min_length=1)
    last_name: str = Field(..., min_length=1)
    email: str = Field(..., min_length=3)
    phone: Optional[str] = None
    ssn: Optional[str] = None
    employer: Optional[str] = None
    annual_income: float = Field(..., gt=0)
    monthly_debt: float = Field(0.0, ge=0)
    requested_amount: float = Field(..., gt=0)
    loan_term_months: int = Field(36, ge=12, le=84)
    loan_purpose: str = Field(..., min_length=1)

class ApplicationSummary(BaseModel):
    id: str
    first_name: str
    last_name: str
    applicant_name: str
    email: str
    phone: Optional[str] = None
    employer: Optional[str] = None
    annual_income: float
    monthly_debt: float
    requested_amount: float
    loan_term_months: int
    loan_purpose: str
    status: str
    risk_tier: str
    credit_score: int
    dti_ratio: float
    decision: str
    monthly_payment: float
    submission_date: str
    created_at: str
    updated_at: str

class ApplicationListResponse(BaseModel):
    total: int
    applications: List[ApplicationSummary]

class CreditBureauScores(BaseModel):
    equifax_score: int
    experian_score: int
    transunion_score: int
    average_score: int
    open_credit_lines: int
    derogatory_marks: int
    inquiries_last_6m: int

class RuleLogItem(BaseModel):
    rule_name: str
    rule_category: str
    rule_result: str
    details: str
    evaluated_at: Optional[str] = None

class VerifiedDocumentItem(BaseModel):
    id: int
    document_type: str
    filename: str
    file_size_bytes: int
    verification_status: str
    ocr_extracted_data: Optional[Dict[str, Any]] = None
    uploaded_at: Optional[str] = None

class AuditTrailItem(BaseModel):
    id: int
    action: str
    actor: str
    rationale: Optional[str] = None
    metadata_json: Optional[Dict[str, Any]] = None
    created_at: Optional[str] = None

class MilestoneItem(BaseModel):
    title: str
    status: str  # completed, in_progress, pending
    timestamp: Optional[str] = None
    description: Optional[str] = None

class ApplicationDetailResponse(BaseModel):
    application_id: str
    applicant: Dict[str, Any]
    loan_details: Dict[str, Any]
    credit_bureau_scores: Optional[CreditBureauScores] = None
    dti_ratio: float
    risk_tier: str
    status: str
    decision: str
    monthly_payment: float
    milestones: List[MilestoneItem]
    automated_rule_logs: List[RuleLogItem]
    verified_documents: List[VerifiedDocumentItem]
    audit_trail: List[AuditTrailItem]

class DecisionRequest(BaseModel):
    decision: str = Field(..., pattern="^(Approved|Rejected|Pending Documents|Auto-Approved|Under Review)$")
    rationale: str = Field(default="", min_length=0)
    requested_document_type: Optional[str] = None
    compliance_acknowledgment: bool = True
    underwriter_id: Optional[str] = "UW-DECK-01"

class DecisionResponse(BaseModel):
    application_id: str
    status: str
    decision: str
    updated_at: str
    audit_entry: Dict[str, Any]

class DocumentUploadRequest(BaseModel):
    document_type: str = Field(..., min_length=1)
    filename: str = Field(..., min_length=1)
    file_content_base64: Optional[str] = None
    file_size_bytes: Optional[int] = 102400

class DocumentUploadResponse(BaseModel):
    document_id: int
    application_id: str
    document_type: str
    filename: str
    verification_status: str
    ocr_extracted_data: Dict[str, Any]
    uploaded_at: str

class AnalyticsMetricsResponse(BaseModel):
    total_applications: int
    auto_approval_rate_percent: float
    under_review_count: int
    average_sla_turnaround_hours: float
    risk_tier_distribution: Dict[str, int]
    hourly_throughput: List[Dict[str, Any]]
    status_counts: Dict[str, int]

class ProblemDetail(BaseModel):
    type: str = "about:blank"
    title: str
    status: int
    detail: str
