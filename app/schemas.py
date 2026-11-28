from typing import Literal
from pydantic import BaseModel, Field


class TransactionEvent(BaseModel):
    txn_id: str
    user_id: str
    amount_inr: float = Field(..., gt=0)
    merchant: str
    category: str
    city: str
    device_id: str
    timestamp: str


class FraudVerdict(BaseModel):
    risk_score: int = Field(..., ge=0, le=100, description="0 = completely safe, 100 = confirmed fraud.")
    risk_level: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    fraud_pattern: str = Field(description="Short technical name of the anomaly (e.g., Velocity Spike, Impossible Travel).")
    cited_policy: str = Field(description="Exact RBI or bank compliance rule ID and title from the retrieved policy manual.")
    recommended_action: Literal["APPROVE", "CHALLENGE_OTP", "FREEZE_AND_DISPUTE"]
    financial_exposure_inr: float = Field(description="Total INR amount at risk across suspicious activity.")
    analyst_reasoning: str = Field(description="2-3 crisp sentences explaining evidence from history and compliance policy.")


class OfficerDecision(BaseModel):
    txn_id: str
    decision: Literal["APPROVED", "FROZEN_AND_DISPUTED"]
    officer_id: str = Field(default="OFFICER_01")
    notes: str = Field(default="")