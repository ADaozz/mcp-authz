from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class IdentityContext(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subject: str
    tenant: str

    roles: list[str] = Field(default_factory=list)
    scopes: list[str] = Field(default_factory=list)

    token: str | None = None
    delegation: str | None = None
