from __future__ import annotations

from abc import ABC, abstractmethod

from app.core.capability import Capability


class BaseAdapter(ABC):
    """Common adapter interface for all executor backends."""

    @abstractmethod
    async def invoke(self, capability: Capability, args: dict) -> dict:
        """Invoke the given capability with arguments and return a dict result."""

        raise NotImplementedError
