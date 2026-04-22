from __future__ import annotations

from app.core.capability import Capability
from app.core.identity import IdentityContext


class ToolExposureFilter:
    """Filter visible capabilities by caller roles."""

    def __init__(self, role_capabilities: dict[str, set[str]]) -> None:
        self._role_capabilities = role_capabilities

    async def filter(
        self,
        identity: IdentityContext,
        capabilities: list[Capability],
    ) -> list[Capability]:
        """Return capabilities that should be exposed to the identity."""

        allowed = set()
        for role in identity.roles:
            allowed.update(self._role_capabilities.get(role, set()))

        if "*" in allowed:
            return capabilities

        return [cap for cap in capabilities if cap.id in allowed]
