from __future__ import annotations

import inspect
from collections.abc import Awaitable, Callable
from typing import Any

from app.adapters.base import BaseAdapter
from app.core.capability import Capability

LocalHandler = Callable[[dict], dict[str, Any] | Awaitable[dict[str, Any]]]


class LocalAdapter(BaseAdapter):
    """Adapter for direct in-process Python callables."""

    def __init__(self) -> None:
        self._handlers: dict[str, LocalHandler] = {}

    def register_handler(self, capability_id: str, handler: LocalHandler) -> None:
        """Register one local handler to a capability id."""

        self._handlers[capability_id] = handler

    async def invoke(self, capability: Capability, args: dict) -> dict:
        """Execute one registered local handler."""

        handler = self._handlers.get(capability.id)
        if handler is None:
            raise KeyError(f"local handler not found for capability '{capability.id}'")

        result = handler(args)
        if inspect.isawaitable(result):
            result = await result

        if not isinstance(result, dict):
            raise TypeError("local handler must return dict")
        return result
