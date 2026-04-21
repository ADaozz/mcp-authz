from __future__ import annotations

from copy import deepcopy

from app.core.capability import Capability
from app.core.identity import IdentityContext
from app.policy.models import PolicyDecision


class PolicyEngine:
    """MVP policy engine: role allow-list with parameter-level self-scope checks."""

    def __init__(self, role_capabilities: dict[str, set[str]]) -> None:
        self._role_capabilities = role_capabilities

    async def evaluate(
        self,
        identity: IdentityContext,
        capability: Capability,
        arguments: dict,
    ) -> PolicyDecision:
        allowed = set()
        for role in identity.roles:
            allowed.update(self._role_capabilities.get(role, set()))

        if "*" not in allowed and capability.id not in allowed:
            return PolicyDecision(
                allowed=False,
                reason=f"role not allowed for capability '{capability.id}'",
            )

        if "admin" in identity.roles:
            return PolicyDecision(allowed=True)

        guarded_keys = ("customer_id", "resource_id", "subject")
        for key in guarded_keys:
            value = arguments.get(key)
            if value is not None and str(value) != identity.subject:
                return PolicyDecision(
                    allowed=False,
                    reason=f"argument '{key}' must match identity.subject",
                )

        rewritten_args = deepcopy(arguments)
        if capability.resource_scope == "customer" and "customer_id" not in rewritten_args:
            rewritten_args["customer_id"] = identity.subject
        if capability.resource_scope == "subject" and "subject" not in rewritten_args:
            rewritten_args["subject"] = identity.subject

        if rewritten_args != arguments:
            return PolicyDecision(allowed=True, rewritten_args=rewritten_args)

        return PolicyDecision(allowed=True)
