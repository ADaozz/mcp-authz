from __future__ import annotations


class Tracing:
    """Placeholder tracing facade for future OpenTelemetry integration."""

    async def start_span(self, name: str) -> None:
        _ = name

    async def end_span(self) -> None:
        return None
