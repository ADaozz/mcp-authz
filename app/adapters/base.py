from __future__ import annotations

from abc import ABC, abstractmethod

from app.core.capability import Capability


class BaseAdapter(ABC):
    @abstractmethod
    async def invoke(self, capability: Capability, args: dict) -> dict:
        raise NotImplementedError
