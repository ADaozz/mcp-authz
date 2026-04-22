from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Capability(BaseModel):
    """Unified capability descriptor for any executable tool source."""

    model_config = ConfigDict(extra="forbid")

    id: str
    name: str
    description: str

    input_schema: dict

    executor_type: Literal["local", "local_langchain", "mcp", "http"]

    resource_scope: str | None = None
    risk_level: Literal["low", "medium", "high"]

    auth_mode: Literal["user", "service", "delegated"]

    policy_tags: list[str] = Field(default_factory=list)
