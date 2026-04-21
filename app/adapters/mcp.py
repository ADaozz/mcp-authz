from __future__ import annotations

import asyncio

from app.adapters.base import BaseAdapter
from app.core.capability import Capability


class MCPAdapter(BaseAdapter):
    """Mock adapter for remote MCP tools."""

    async def invoke(self, capability: Capability, args: dict) -> dict:
        await asyncio.sleep(0)
        return {
            "status": "ok",
            "source": "mcp",
            "capability_id": capability.id,
            "arguments": args,
        }
