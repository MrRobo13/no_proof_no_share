# No Proof, No Share

An open technical concept and starter reference implementation for reducing the spread of non-consensual intimate media.

Core principle:

**If rights cannot be verified, sharing must not proceed.**

This repository contains:
- a FastAPI backend for share request orchestration
- one-time approval token flow
- a browser-side JavaScript SDK
- a participant match service API stub for future biometric / visual match integration

## What this starter does

- Creates a sensitive-media share request
- Requires approval from all identified participants
- Uses one-time approval challenges tied to one share request
- Returns a final decision: `ALLOW`, `DENY`, `PENDING`, or `EXPIRED`

## What it does not do yet

- robust watermark extraction
- platform-native OS enforcement
- production-grade face matching
- legal identity verification
- C2PA integration

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn src.app:app --reload
```

Open `web/example.html` in a local server or wire `web/platform_sdk.js` into your frontend.

## Main API endpoints

- `GET /health`
- `POST /share-requests`
- `GET /share-requests/{id}`
- `POST /share-requests/{id}/approve`
- `POST /share-requests/{id}/deny`
- `POST /share-requests/{id}/decision`
- `POST /participant-match/evaluate`

## Suggested next steps

1. Replace in-memory store with PostgreSQL
2. Add signed approval receipts
3. Add content marker extraction
4. Add participant match confidence scoring
5. Add platform upload middleware
6. Add audit/event logging

## Publishing

For open collaboration, publish this repo publicly and keep the message simple:

- problem
- protocol
- starter code
- extension points

Good default places:
- GitHub for the code
- GitHub README + a short white paper PDF/Doc
- LinkedIn post for visibility
- direct outreach to trust & safety teams and online safety orgs
