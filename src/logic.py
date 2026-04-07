from __future__ import annotations

from .models import (
    ApprovalPayload,
    DecisionResponse,
    DenyPayload,
    ParticipantMatchInput,
    ParticipantMatchResult,
    ShareRequestRecord,
    utc_now,
)

VISUAL_MATCH_THRESHOLD = 0.80
REVIEW_THRESHOLD = 0.60


def is_expired(record: ShareRequestRecord) -> bool:
    return utc_now() > record.expires_at


def refresh_status(record: ShareRequestRecord) -> ShareRequestRecord:
    if is_expired(record):
        record.status = "EXPIRED"
        for challenge in record.challenges.values():
            if challenge.state == "PENDING":
                challenge.state = "EXPIRED"
                challenge.decision_reason = "Challenge expired"
        return record

    if any(ch.state == "DENIED" for ch in record.challenges.values()):
        record.status = "DENY"
        return record

    if all(ch.state == "APPROVED" for ch in record.challenges.values()):
        record.status = "ALLOW"
        return record

    record.status = "PENDING"
    return record


def approve(record: ShareRequestRecord, payload: ApprovalPayload) -> ShareRequestRecord:
    refresh_status(record)
    if record.status in {"DENY", "ALLOW", "EXPIRED"}:
        return record

    challenge = record.challenges[payload.participant_id]
    if challenge.challenge_token != payload.challenge_token:
        raise ValueError("Invalid challenge token")

    challenge.visual_match_confidence = payload.visual_match_confidence
    challenge.responded_at = utc_now()

    if payload.visual_match_confidence >= VISUAL_MATCH_THRESHOLD:
        challenge.state = "APPROVED"
        challenge.decision_reason = "Participant verified and approved"
    else:
        challenge.state = "DENIED"
        challenge.decision_reason = "Visual match below threshold"

    return refresh_status(record)


def deny(record: ShareRequestRecord, payload: DenyPayload) -> ShareRequestRecord:
    refresh_status(record)
    if record.status in {"DENY", "ALLOW", "EXPIRED"}:
        return record

    challenge = record.challenges[payload.participant_id]
    if challenge.challenge_token != payload.challenge_token:
        raise ValueError("Invalid challenge token")

    challenge.state = "DENIED"
    challenge.decision_reason = payload.reason
    challenge.responded_at = utc_now()
    return refresh_status(record)


def decision(record: ShareRequestRecord) -> DecisionResponse:
    refresh_status(record)
    missing = [
        pid for pid, challenge in record.challenges.items() if challenge.state == "PENDING"
    ]

    reasons = {
        "ALLOW": "All required participants approved",
        "DENY": "One or more required participants denied or failed verification",
        "PENDING": "Awaiting approvals from all required participants",
        "EXPIRED": "Share request expired before full approval",
    }

    return DecisionResponse(
        request_id=record.request_id,
        status=record.status,
        reason=reasons[record.status],
        missing_participants=missing,
    )


def evaluate_participant_match(payload: ParticipantMatchInput) -> ParticipantMatchResult:
    # Placeholder for real biometric / participant matching.
    # Here we provide a deterministic mock rule so the integration path is clear.
    seed_text = f"{payload.share_request_id}:{payload.participant_id}:{payload.content_fingerprint}"
    pseudo_score = (sum(ord(c) for c in seed_text) % 100) / 100.0

    if pseudo_score >= VISUAL_MATCH_THRESHOLD:
        return ParticipantMatchResult(
            share_request_id=payload.share_request_id,
            participant_id=payload.participant_id,
            match_confidence=pseudo_score,
            matched=True,
            reason="High-confidence participant/content match",
            manual_review_recommended=False,
        )

    if pseudo_score >= REVIEW_THRESHOLD:
        return ParticipantMatchResult(
            share_request_id=payload.share_request_id,
            participant_id=payload.participant_id,
            match_confidence=pseudo_score,
            matched=False,
            reason="Medium-confidence match; human review recommended",
            manual_review_recommended=True,
        )

    return ParticipantMatchResult(
        share_request_id=payload.share_request_id,
        participant_id=payload.participant_id,
        match_confidence=pseudo_score,
        matched=False,
        reason="Low-confidence participant/content match",
        manual_review_recommended=False,
    )
