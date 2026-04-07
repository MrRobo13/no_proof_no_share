from __future__ import annotations

from typing import Dict, Optional

from .models import ShareRequestRecord


class InMemoryStore:
    def __init__(self) -> None:
        self._share_requests: Dict[str, ShareRequestRecord] = {}

    def create_share_request(self, record: ShareRequestRecord) -> ShareRequestRecord:
        self._share_requests[record.request_id] = record
        return record

    def get_share_request(self, request_id: str) -> Optional[ShareRequestRecord]:
        return self._share_requests.get(request_id)

    def save_share_request(self, record: ShareRequestRecord) -> ShareRequestRecord:
        self._share_requests[record.request_id] = record
        return record


store = InMemoryStore()
