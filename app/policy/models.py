from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class PolicyDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    allowed: bool
    reason: str | None = None

    rewritten_args: dict | None = None
