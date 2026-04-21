from __future__ import annotations

from app.core.capability import Capability


class CapabilityRegistry:
    def __init__(self) -> None:
        self._capabilities: dict[str, Capability] = {}

    async def register(self, capability: Capability) -> None:
        if capability.id in self._capabilities:
            raise ValueError(f"capability '{capability.id}' already exists")
        self._capabilities[capability.id] = capability

    async def get(self, capability_id: str) -> Capability:
        capability = self._capabilities.get(capability_id)
        if capability is None:
            raise KeyError(capability_id)
        return capability

    async def list(self) -> list[Capability]:
        return list(self._capabilities.values())
