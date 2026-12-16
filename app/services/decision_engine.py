from typing import Dict, Any, List, Tuple
import math

class DecisionEngine:
    """Automated Loan Scoring & Rule Execution Service (REQ-B-007)."""

    @staticmethod
    def calculate_dti(monthly_debt: float, annual_income: float) -> float:
        if annual_income <= 0:
            return 100.0
        monthly_income = annual_income / 12.0
        return round((monthly_debt / monthly_income) * 100.0, 2)

    @staticmethod
    def calculate_monthly_payment(principal: float, annual_rate: float, months: int) -> float:
        if months <= 0:
            return 0.0
        if annual_rate <= 0:
            return round(principal / months, 2)
        r = (annual_rate / 100.0) / 12.0
        payment = (principal * r) / (1.0 - math.pow(1.0 + r, -months))
        return round(payment, 2)

    @classmethod
    def evaluate_application(cls, app_data: Dict[str, Any]) -> Dict[str, Any]:
        annual_income = float(app_data.get("annual_income", 0.0))
        monthly_debt = float(app_data.get("monthly_debt", 0.0))
        requested_amount = float(app_data.get("requested_amount", 0.0))
        months = int(app_data.get("loan_term_months", 36))

        # Synthetic Bureau Evaluation
        # High income/debt balance heuristic
        base_score = 680
        if annual_income >= 150000:
            base_score += 70
        elif annual_income >= 90000:
            base_score += 40
        elif annual_income < 40000:
            base_score -= 50

        dti = cls.calculate_dti(monthly_debt, annual_income)
        if dti < 25:
            base_score += 35
        elif dti > 45:
            base_score -= 60
        elif dti > 38:
            base_score -= 25

        credit_score = max(520, min(820, base_score))

        # Determine Tier
        if credit_score >= 740:
            risk_tier = "Tier A"
            interest_rate = 6.25
        elif credit_score >= 670:
            risk_tier = "Tier B"
            interest_rate = 8.50
        elif credit_score >= 600:
            risk_tier = "Tier C"
            interest_rate = 12.00
        else:
            risk_tier = "Tier D"
            interest_rate = 17.50

        monthly_payment = cls.calculate_monthly_payment(requested_amount, interest_rate, months)

        # Rule evaluation
        rule_logs: List[Dict[str, str]] = []

        # Rule 1: Credit Score Threshold
        if credit_score >= 660:
            r1 = {"rule_name": "Minimum Credit Score (>= 660)", "rule_category": "Credit Risk", "rule_result": "PASS", "details": f"Experian score {credit_score} exceeds minimum 660 threshold"}
        elif credit_score >= 600:
            r1 = {"rule_name": "Minimum Credit Score (>= 660)", "rule_category": "Credit Risk", "rule_result": "REVIEW", "details": f"Score {credit_score} is between 600-659; requires manual exception"}
        else:
            r1 = {"rule_name": "Minimum Credit Score (>= 660)", "rule_category": "Credit Risk", "rule_result": "FAIL", "details": f"Score {credit_score} falls below statutory underwriting limit"}
        rule_logs.append(r1)

        # Rule 2: DTI Ratio
        if dti <= 35.0:
            r2 = {"rule_name": "Debt-to-Income Cap (<= 43%)", "rule_category": "DTI Ratio", "rule_result": "PASS", "details": f"DTI {dti}% is within preferred 35% benchmark"}
        elif dti <= 43.0:
            r2 = {"rule_name": "Debt-to-Income Cap (<= 43%)", "rule_category": "DTI Ratio", "rule_result": "PASS", "details": f"DTI {dti}% meets regulatory 43% cap"}
        elif dti <= 48.0:
            r2 = {"rule_name": "Debt-to-Income Cap (<= 43%)", "rule_category": "DTI Ratio", "rule_result": "REVIEW", "details": f"DTI {dti}% exceeds 43%; requires secondary underwriter review"}
        else:
            r2 = {"rule_name": "Debt-to-Income Cap (<= 43%)", "rule_category": "DTI Ratio", "rule_result": "FAIL", "details": f"DTI {dti}% exceeds statutory maximum 43% limit"}
        rule_logs.append(r2)

        # Rule 3: Loan to Income Ratio
        lti_ratio = round((requested_amount / annual_income) * 100.0, 2) if annual_income > 0 else 100.0
        if lti_ratio <= 150.0:
            r3 = {"rule_name": "Loan-to-Income Exposure", "rule_category": "Exposure", "rule_result": "PASS", "details": f"Loan amount is {lti_ratio}% of annual revenue"}
        elif lti_ratio <= 250.0:
            r3 = {"rule_name": "Loan-to-Income Exposure", "rule_category": "Exposure", "rule_result": "REVIEW", "details": f"High exposure ({lti_ratio}%); requires liquidity collateral verification"}
        else:
            r3 = {"rule_name": "Loan-to-Income Exposure", "rule_category": "Exposure", "rule_result": "FAIL", "details": f"Loan amount exceeds 250% of annual income"}
        rule_logs.append(r3)

        # Rule 4: Volume Routing
        if requested_amount > 250000.0:
            r4 = {"rule_name": "Commercial Volume Review (> $250k)", "rule_category": "Underwriting Desk", "rule_result": "REVIEW", "details": f"Requested amount ${requested_amount:,.2f} exceeds instant auto-approval cap of $250,000"}
            rule_logs.append(r4)

        # Overall automated decision
        has_fail = any(r["rule_result"] == "FAIL" for r in rule_logs)
        has_review = any(r["rule_result"] == "REVIEW" for r in rule_logs)

        if has_fail:
            status = "Rejected"
            decision = "Automated Rejection: Criteria not met"
        elif has_review or risk_tier in ("Tier B", "Tier C") or requested_amount > 250000.0:
            status = "Under Review"
            decision = "Referred to Underwriting Desk"
        else:
            status = "Auto-Approved"
            decision = "Instant Auto-Approval: All automated criteria passed"

        return {
            "credit_score": credit_score,
            "equifax_score": credit_score - 3,
            "experian_score": credit_score,
            "transunion_score": credit_score + 3,
            "dti_ratio": dti,
            "risk_tier": risk_tier,
            "status": status,
            "decision": decision,
            "monthly_payment": monthly_payment,
            "rule_logs": rule_logs,
        }
