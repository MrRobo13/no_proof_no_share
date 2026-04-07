from __future__ import annotations

from fastapi import FastAPI, HTTPException

from .logic import approve, decision, deny, evaluate_participant_match
from .models import (
    ApprovalPayload,
    CreateShareRequest,
    DenyPayload,
    ParticipantMatchInput,
    ShareRequestRecord,
)
from .store import store

app = FastAPI(title="No Proof, No Share API", version="0.2.0")


@app.get("/health")
def health() -> dict:
    return {"ok": True}


@app.post("/share-requests", response_model=ShareRequestRecord)
def create_share_request(payload: CreateShareRequest) -> ShareRequestRecord:
    if payload.requester_participant_id not in payload.participant_ids:
        raise HTTPException(status_code=400, detail="Requester must be listed as a participant")

    if len(set(payload.participant_ids)) != len(payload.participant_ids):
        raise HTTPException(status_code=400, detail="Duplicate participant_ids are not allowed")

    record = ShareRequestRecord.from_create(payload)
    return store.create_share_request(record)


@app.get("/share-requests/{request_id}", response_model=ShareRequestRecord)
def get_share_request(request_id: str) -> ShareRequestRecord:
    record = store.get_share_request(request_id)
    if not record:
        raise HTTPException(status_code=404, detail="Share request not found")
    return record


@app.post("/share-requests/{request_id}/approve", response_model=ShareRequestRecord)
def approve_share_request(request_id: str, payload: ApprovalPayload) -> ShareRequestRecord:
    record = store.get_share_request(request_id)
    if not record:
        raise HTTPException(status_code=404, detail="Share request not found")

    if payload.participant_id not in record.challenges:
        raise HTTPException(status_code=400, detail="Participant not required for this request")

    try:
        updated = approve(record, payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return store.save_share_request(updated)


@app.post("/share-requests/{request_id}/deny", response_model=ShareRequestRecord)
def deny_share_request(request_id: str, payload: DenyPayload) -> ShareRequestRecord:
    record = store.get_share_request(request_id)
    if not record:
        raise HTTPException(status_code=404, detail="Share request not found")

    if payload.participant_id not in record.challenges:
        raise HTTPException(status_code=400, detail="Participant not required for this request")

    try:
        updated = deny(record, payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return store.save_share_request(updated)


@app.post("/share-requests/{request_id}/decision")
def get_decision(request_id: str) -> dict:
    record = store.get_share_request(request_id)
    if not record:
        raise HTTPException(status_code=404, detail="Share request not found")
    return decision(record).model_dump()


@app.post("/participant-match/evaluate")
def participant_match(payload: ParticipantMatchInput) -> dict:
    return evaluate_participant_match(payload).model_dump()
