from __future__ import annotations

import os
from contextlib import asynccontextmanager
from typing import Any, Callable, Literal

from app.adapters.base import BaseAdapter
from app.core.capability import Capability

TransportMode = Literal["inprocess", "stdio"]


class MCPAdapter(BaseAdapter):
    """Adapter that invokes MCP tools through a real MCP client.

    Default mode uses in-process FastMCP transport for stable local testing.
    """

    def __init__(
        self,
        command: str,
        args: list[str],
        env: dict[str, str] | None = None,
        capability_prefix: str = "mcp",
        transport_mode: TransportMode = "inprocess",
        server_factory: Callable[[], Any] | None = None,
        timeout_seconds: float = 15.0,
    ) -> None:
        self._command = command
        self._args = args
        self._env = env or {}
        self._capability_prefix = capability_prefix
        self._transport_mode = transport_mode
        self._server_factory = server_factory
        self._timeout_seconds = timeout_seconds

        self._capability_to_tool_name: dict[str, str] = {}
        self._server_instance: Any | None = None

    async def list_capabilities(
        self,
        tool_metadata_overrides: dict[str, dict] | None = None,
    ) -> list[Capability]:
        """Discover MCP tools and convert them into Capability objects."""

        overrides = tool_metadata_overrides or {}
        async with self._client() as client:
            tools = await client.list_tools()

        capabilities: list[Capability] = []
        for tool in tools:
            name = str(getattr(tool, "name", ""))
            if not name:
                continue

            capability_id = f"{self._capability_prefix}.{name}"
            self._capability_to_tool_name[capability_id] = name

            override = overrides.get(name, {})
            input_schema = (
                getattr(tool, "inputSchema", None)
                or getattr(tool, "input_schema", None)
                or {"type": "object", "properties": {}}
            )
            description = str(getattr(tool, "description", ""))

            capabilities.append(
                Capability(
                    id=capability_id,
                    name=name,
                    description=description,
                    input_schema=input_schema,
                    executor_type="mcp",
                    resource_scope=override.get("resource_scope"),
                    risk_level=override.get("risk_level", "medium"),
                    auth_mode=override.get("auth_mode", "delegated"),
                    policy_tags=override.get("policy_tags", ["mcp"]),
                )
            )

        return capabilities

    async def invoke(self, capability: Capability, args: dict) -> dict:
        """Invoke one MCP tool corresponding to a registered capability."""

        tool_name = self._capability_to_tool_name.get(capability.id, capability.name)
        async with self._client() as client:
            result = await client.call_tool(tool_name, args)

        return self._normalize_result(result=result, capability_id=capability.id)

    @asynccontextmanager
    async def _client(self):
        Client, transport = self._create_client_and_transport()

        async with Client(
            transport,
            init_timeout=self._timeout_seconds,
            timeout=self._timeout_seconds,
        ) as client:
            yield client

    def _create_client_and_transport(self) -> tuple[Any, Any]:
        try:
            from fastmcp import Client
            from fastmcp.client.transports import FastMCPTransport, StdioTransport
        except Exception as exc:  # pragma: no cover - import guard
            raise RuntimeError(
                "fastmcp package is required for MCPAdapter. Install dependencies from requirements.txt"
            ) from exc

        if self._transport_mode == "inprocess":
            server = self._ensure_server_instance()
            return Client, FastMCPTransport(server)

        merged_env = dict(os.environ)
        merged_env.update(self._env)
        transport = StdioTransport(
            command=self._command,
            args=self._args,
            env=merged_env,
        )
        return Client, transport

    def _ensure_server_instance(self) -> Any:
        if self._server_instance is not None:
            return self._server_instance

        factory = self._server_factory
        if factory is None:
            from app.examples.mcp_server import create_mcp_server

            factory = create_mcp_server

        self._server_instance = factory()
        return self._server_instance

    def _normalize_result(self, result: Any, capability_id: str) -> dict:
        structured = getattr(result, "structured_content", None)
        if structured is None:
            structured = getattr(result, "structuredContent", None)
        if structured is None:
            structured = getattr(result, "data", None)

        if isinstance(structured, dict):
            payload: dict[str, Any] = dict(structured)
        elif structured is not None:
            payload = {"data": structured}
        else:
            payload = {}

        text_chunks: list[str] = []
        for item in getattr(result, "content", []) or []:
            text = getattr(item, "text", None)
            if text is None and isinstance(item, dict):
                text = item.get("text")
            if text:
                text_chunks.append(str(text))

        if text_chunks and "text" not in payload:
            payload["text"] = "\n".join(text_chunks)

        if not payload:
            payload = {"status": "ok"}

        payload.setdefault("status", "ok")
        payload.setdefault("source", "mcp")
        payload.setdefault("capability_id", capability_id)

        is_error = getattr(result, "is_error", None)
        if is_error is None:
            is_error = getattr(result, "isError", False)
        if is_error:
            raise RuntimeError(payload.get("text") or "mcp tool error")

        return payload
