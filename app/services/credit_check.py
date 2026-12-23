"""Credit check provider strategy pattern interface and Phase 1 simulated provider."""
from abc import ABC, abstractmethod
from typing import Optional
import hashlib

class ICreditCheckProvider(ABC):
    @abstractmethod
    def get_credit_score(self, applicant_name: str, requested_score: Optional[int] = None) -> int:
        """Returns deterministic credit score for an applicant."""
        pass

class MockSimulatedCreditProvider(ICreditCheckProvider):
    """Phase 1 deterministic credit score provider."""

    def get_credit_score(self, applicant_name: str, requested_score: Optional[int] = None) -> int:
        if requested_score is not None and 300 <= requested_score <= 850:
            return requested_score
            
        # Deterministic score based on applicant name if not explicitly provided
        name_clean = applicant_name.strip().lower()
        if "prime" in name_clean or "elena" in name_clean:
            return 740
        if "borderline" in name_clean:
            return 660
        if "subprime" in name_clean or "reject" in name_clean:
            return 580
            
        # Stable hash fallback mapped to range 620-780
        h = int(hashlib.md5(name_clean.encode("utf-8")).hexdigest(), 16)
        return 620 + (h % 161)
