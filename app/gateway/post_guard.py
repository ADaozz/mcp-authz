from __future__ import annotations

from typing import Any

from app.core.capability import Capability
from app.core.identity import IdentityContext


class PostInvokeGuard:
    """Apply result-level guardrails such as sensitive-field redaction."""

    def __init__(self) -> None:
        self._sensitive_keys = {
            "token",
            "secret",
            "password",
            "api_key",
            "salary",
            "ssn_masked",
            "email",
        }

    async def process(
        self,
        result: dict,
        capability: Capability,
        identity: IdentityContext,
    ) -> dict:
        """Return post-processed result payload.

        Admin role bypasses redaction for operational visibility.
        """

        _ = capability
        if "admin" in identity.roles:
            return result
        return self._redact(result)

    def _redact(self, value: Any) -> Any:
        if isinstance(value, dict):
            output = {}
            for key, item in value.items():
                if key.lower() in self._sensitive_keys:
                    output[key] = "***REDACTED***"
                else:
                    output[key] = self._redact(item)
            return output
        if isinstance(value, list):
            return [self._redact(item) for item in value]
        return value
