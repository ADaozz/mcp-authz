from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.core.identity import IdentityContext


class AuditEntry(BaseModel):
    """Normalized audit record for one invocation attempt."""

    model_config = ConfigDict(extra="forbid")

    timestamp: datetime
    subject: str
    tenant: str
    capability: str
    args_hash: str
    decision: Literal["allow", "deny"]
    latency_ms: float


class AuditLogger:
    """In-memory audit sink for MVP and tests."""

    def __init__(self) -> None:
        self._entries: list[AuditEntry] = []

    async def log(
        self,
        identity: IdentityContext,
        capability: str,
        args: dict,
        decision: Literal["allow", "deny"],
        latency_ms: float,
    ) -> None:
        """Append one audit entry."""

        serialized = json.dumps(args, sort_keys=True, ensure_ascii=True, default=str)
        args_hash = hashlib.sha256(serialized.encode("utf-8")).hexdigest()

        self._entries.append(
            AuditEntry(
                timestamp=datetime.now(UTC),
                subject=identity.subject,
                tenant=identity.tenant,
                capability=capability,
                args_hash=args_hash,
                decision=decision,
                latency_ms=latency_ms,
            )
        )

    async def list(self) -> list[AuditEntry]:
        """Return a snapshot of all audit entries."""

        return list(self._entries)
