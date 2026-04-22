from __future__ import annotations

import json
import os
import shlex
import sys
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class AppSettings(BaseModel):
    """Application runtime settings loaded from environment variables."""

    model_config = ConfigDict(extra="forbid")

    app_host: str = "127.0.0.1"
    app_port: int = 8000

    mcp_server_enabled: bool = True
    mcp_transport_mode: Literal["inprocess", "stdio"] = "inprocess"
    mcp_server_command: str = Field(default_factory=lambda: sys.executable)
    mcp_server_args: list[str] = Field(default_factory=lambda: ["-m", "app.examples.mcp_server"])
    mcp_server_env: dict[str, str] = Field(default_factory=dict)

    @classmethod
    def from_env(cls) -> "AppSettings":
        """Build settings from process environment."""

        app_host = os.getenv("APP_HOST", "127.0.0.1")
        app_port = int(os.getenv("APP_PORT", "8000"))

        mcp_server_enabled = os.getenv("MCP_SERVER_ENABLED", "true").strip().lower() in {
            "1",
            "true",
            "yes",
            "on",
        }
        mcp_transport_mode = os.getenv("MCP_TRANSPORT_MODE", "inprocess").strip().lower()
        if mcp_transport_mode not in {"inprocess", "stdio"}:
            mcp_transport_mode = "inprocess"

        mcp_server_command = os.getenv("MCP_SERVER_COMMAND", sys.executable)
        mcp_server_args_raw = os.getenv("MCP_SERVER_ARGS", "-m app.examples.mcp_server")
        mcp_server_args = shlex.split(mcp_server_args_raw)

        mcp_server_env_raw = os.getenv("MCP_SERVER_ENV_JSON", "{}")
        try:
            mcp_server_env = json.loads(mcp_server_env_raw)
        except json.JSONDecodeError:
            mcp_server_env = {}

        if not isinstance(mcp_server_env, dict):
            mcp_server_env = {}

        return cls(
            app_host=app_host,
            app_port=app_port,
            mcp_server_enabled=mcp_server_enabled,
            mcp_transport_mode=mcp_transport_mode,
            mcp_server_command=mcp_server_command,
            mcp_server_args=mcp_server_args,
            mcp_server_env={str(k): str(v) for k, v in mcp_server_env.items()},
        )
