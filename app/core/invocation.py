from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from app.core.identity import IdentityContext


class InvocationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    capability_id: str
    arguments: dict = Field(default_factory=dict)

    identity: IdentityContext
