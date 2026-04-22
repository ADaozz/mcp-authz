from __future__ import annotations

import asyncio
from typing import Any

from app.adapters.base import BaseAdapter
from app.core.capability import Capability


class LangChainToolAdapter(BaseAdapter):
    """Adapter that executes LangChain tools under the unified capability contract."""

    def __init__(self) -> None:
        self._tools: dict[str, Any] = {}

    def register_tool(self, capability_id: str, tool_obj: Any) -> None:
        """Bind one capability id to one LangChain tool object."""

        self._tools[capability_id] = tool_obj

    def tool_to_capability(
        self,
        tool_obj: Any,
        capability_id: str,
        risk_level: str,
        auth_mode: str,
        policy_tags: list[str],
        resource_scope: str | None = None,
    ) -> Capability:
        """Convert a LangChain tool object into a generic Capability model."""

        name = str(getattr(tool_obj, "name", capability_id))
        description = str(getattr(tool_obj, "description", ""))
        input_schema = self._extract_input_schema(tool_obj)

        return Capability(
            id=capability_id,
            name=name,
            description=description,
            input_schema=input_schema,
            executor_type="local_langchain",
            resource_scope=resource_scope,
            risk_level=risk_level,
            auth_mode=auth_mode,
            policy_tags=policy_tags,
        )

    async def invoke(self, capability: Capability, args: dict) -> dict:
        """Execute a registered LangChain tool by capability id."""

        tool_obj = self._tools.get(capability.id)
        if tool_obj is None:
            raise KeyError(f"langchain tool not found for capability '{capability.id}'")

        result = await self._ainvoke_tool(tool_obj, args)
        if isinstance(result, dict):
            payload = dict(result)
        else:
            payload = {"result": result}

        payload.setdefault("status", "ok")
        payload.setdefault("source", "local_langchain")
        payload.setdefault("capability_id", capability.id)
        return payload

    async def _ainvoke_tool(self, tool_obj: Any, args: dict) -> Any:
        # Prefer the underlying callable for test/runtime stability.
        coroutine = getattr(tool_obj, "coroutine", None)
        if callable(coroutine):
            return await coroutine(**args)

        func = getattr(tool_obj, "func", None)
        if callable(func):
            loop = asyncio.get_running_loop()
            return await loop.run_in_executor(None, lambda: func(**args))

        if hasattr(tool_obj, "ainvoke"):
            return await tool_obj.ainvoke(args)
        if hasattr(tool_obj, "arun"):
            return await tool_obj.arun(args)

        if hasattr(tool_obj, "invoke"):
            loop = asyncio.get_running_loop()
            return await loop.run_in_executor(None, lambda: tool_obj.invoke(args))

        if callable(tool_obj):
            loop = asyncio.get_running_loop()
            return await loop.run_in_executor(None, lambda: tool_obj(**args))

        raise TypeError("unsupported langchain tool object")

    def _extract_input_schema(self, tool_obj: Any) -> dict:
        args_schema = getattr(tool_obj, "args_schema", None)
        if args_schema is not None:
            model_json_schema = getattr(args_schema, "model_json_schema", None)
            if callable(model_json_schema):
                return model_json_schema()

        args = getattr(tool_obj, "args", None)
        if isinstance(args, dict):
            return {"type": "object", "properties": args}

        return {"type": "object", "properties": {}}
