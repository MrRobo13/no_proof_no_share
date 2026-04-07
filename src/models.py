from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Literal, Optional
from uuid import uuid4

from pydantic import BaseModel, Field

DecisionStatus = Literal["PENDING", "ALLOW", "DENY", "EXPIRED"]
ApprovalState = Literal["PENDING", "APPROVED", "DENIED", "EXPIRED"]


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ShareContext(BaseModel):
    platform: str = "web"
    share_type: str = "upload"
    audience: str = "private"
    extra: Dict[str, Any] = Field(default_factory=dict)


class CreateShareRequest(BaseModel):
    content_fingerprint: str
    is_sensitive: bool = True
    participant_ids: List[str]
    requester_participant_id: str
    context: ShareContext = Field(default_factory=ShareContext)
    expires_in_minutes: int = 30


class ApprovalChallenge(BaseModel):
    participant_id: str
    challenge_token: str
    state: ApprovalState = "PENDING"
    visual_match_required: bool = True
    visual_match_confidence: Optional[float] = None
    decision_reason: Optional[str] = None
    created_at: datetime = Field(default_factory=utc_now)
    responded_at: Optional[datetime] = None


class ShareRequestRecord(BaseModel):
    request_id: str = Field(default_factory=lambda: str(uuid4()))
    content_fingerprint: str
    is_sensitive: bool = True
    participant_ids: List[str]
    requester_participant_id: str
    context: ShareContext
    challenges: Dict[str, ApprovalChallenge]
    status: DecisionStatus = "PENDING"
    created_at: datetime = Field(default_factory=utc_now)
    expires_at: datetime

    @classmethod
    def from_create(cls, payload: CreateShareRequest) -> "ShareRequestRecord":
        expires_at = utc_now() + timedelta(minutes=payload.expires_in_minutes)
        challenges = {
            pid: ApprovalChallenge(participant_id=pid, challenge_token=str(uuid4()))
            for pid in payload.participant_ids
        }
        return cls(
            content_fingerprint=payload.content_fingerprint,
            is_sensitive=payload.is_sensitive,
            participant_ids=payload.participant_ids,
            requester_participant_id=payload.requester_participant_id,
            context=payload.context,
            challenges=challenges,
            expires_at=expires_at,
        )


class ApprovalPayload(BaseModel):
    participant_id: str
    challenge_token: str
    visual_match_confidence: float = Field(ge=0.0, le=1.0)
    signed_receipt: Optional[str] = None


class DenyPayload(BaseModel):
    participant_id: str
    challenge_token: str
    reason: str = "Participant denied request"


class DecisionResponse(BaseModel):
    request_id: str
    status: DecisionStatus
    reason: str
    missing_participants: List[str] = Field(default_factory=list)


class ParticipantMatchInput(BaseModel):
    share_request_id: str
    participant_id: str
    content_fingerprint: str
    visual_reference_id: Optional[str] = None
    claimed_identity_id: Optional[str] = None


class ParticipantMatchResult(BaseModel):
    share_request_id: str
    participant_id: str
    match_confidence: float = Field(ge=0.0, le=1.0)
    matched: bool
    reason: str
    manual_review_recommended: bool = False
