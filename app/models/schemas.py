"""Pydantic schemas and DTOs for ALAS Platform."""
from decimal import Decimal
from typing import List, Optional, Any, Dict
from pydantic import BaseModel, Field, field_validator

class LoanApplicationCreate(BaseModel):
    applicant_name: str = Field(..., min_length=2, max_length=120)
    requested_amount: Decimal = Field(..., gt=0)
    term_months: int = Field(...)
    annual_income: Decimal = Field(..., gt=0)
    monthly_debt: Decimal = Field(..., ge=0)
    credit_score: Optional[int] = Field(None, ge=300, le=850)
    is_mock_data: bool = False

    @field_validator("term_months")
    @classmethod
    def validate_term(cls, v: int) -> int:
        allowed = [12, 24, 36, 48, 60]
        if v not in allowed:
            raise ValueError(f"term_months must be one of {allowed}")
        return v

class DecisionResult(BaseModel):
    application_id: str
    decision_status: str  # APPROVED, REJECTED, MANUAL_REVIEW
    approved_apr: Optional[Decimal] = None
    dti_ratio: Decimal
    credit_score_used: int
    rule_version_id: str
    outcome_checksum: str
    decision_reasons: List[str] = []
    created_at: str

class LoanApplicationListItem(BaseModel):
    application_id: str
    applicant_name: str
    requested_amount: Decimal
    term_months: int
    annual_income: Decimal
    monthly_debt: Decimal
    decision_status: str
    approved_apr: Optional[Decimal] = None
    dti_ratio: Decimal
    credit_score_used: int
    outcome_checksum: str
    created_at: str

class LoanApplicationDetail(BaseModel):
    application_id: str
    applicant_name: str
    requested_amount: Decimal
    term_months: int
    annual_income: Decimal
    monthly_debt: Decimal
    decision_status: str
    approved_apr: Optional[Decimal] = None
    dti_ratio: Decimal
    credit_score_used: int
    rule_version_id: str
    outcome_checksum: str
    decision_reasons: List[str] = []
    rule_trace: Dict[str, Any] = {}
    created_at: str

class RuleVersionCreate(BaseModel):
    max_loan_amount: Decimal = Field(Decimal("100000.00"), gt=0)
    min_annual_income: Decimal = Field(Decimal("30000.00"), gt=0)
    max_dti_ratio: Decimal = Field(Decimal("0.4000"), gt=0, le=1)
    min_credit_score: int = Field(650, ge=300, le=850)
    base_interest_rate: Decimal = Field(Decimal("6.5000"), ge=0)
    borderline_credit_min: int = Field(650, ge=300, le=850)
    borderline_credit_max: int = Field(669, ge=300, le=850)

class RuleVersionResponse(BaseModel):
    rule_version_id: str
    version_number: int
    status: str  # DRAFT, ACTIVE, ARCHIVED
    max_loan_amount: Decimal
    min_annual_income: Decimal
    max_dti_ratio: Decimal
    min_credit_score: int
    base_interest_rate: Decimal
    borderline_credit_min: int
    borderline_credit_max: int
    config_checksum: str
    created_at: str

class RulePublishRequest(BaseModel):
    mfa_code: Optional[str] = "123456"

class SimulationRequest(BaseModel):
    annual_income: Decimal = Field(..., gt=0)
    monthly_debt: Decimal = Field(..., ge=0)
    credit_score: int = Field(..., ge=300, le=850)
    requested_amount: Decimal = Field(..., gt=0)
    term_months: int = Field(...)

    @field_validator("term_months")
    @classmethod
    def validate_term(cls, v: int) -> int:
        allowed = [12, 24, 36, 48, 60]
        if v not in allowed:
            raise ValueError(f"term_months must be one of {allowed}")
        return v

class SimulationResponse(BaseModel):
    decision_outcome: str
    computed_apr: Optional[Decimal] = None
    dti_ratio: Decimal
    credit_score: int
    outcome_checksum: str
    rule_trace: Dict[str, Any]
    rule_version_id: str

class AuditLogItem(BaseModel):
    audit_id: str
    application_id: str
    rule_version_id: str
    decision_outcome: str
    computed_apr: Optional[Decimal] = None
    outcome_checksum: str
    evaluated_at: str

class ReplayResponse(BaseModel):
    audit_id: str
    historical_checksum: str
    recomputed_checksum: str
    parity_verified: bool
    decision_outcome: str
    computed_apr: Optional[Decimal] = None
