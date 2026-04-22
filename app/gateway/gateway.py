from __future__ import annotations

from time import perf_counter

from app.adapters.base import BaseAdapter
from app.core.invocation import InvocationRequest
from app.gateway.post_guard import PostInvokeGuard
from app.observability.audit import AuditLogger
from app.policy.engine import PolicyEngine
from app.registry.registry import CapabilityRegistry


class CapabilityNotFoundError(Exception):
    """Raised when invocation references an unknown capability id."""


class AuthorizationError(Exception):
    """Raised when policy evaluation denies invocation."""


class InvocationExecutionError(Exception):
    """Raised when adapter execution fails."""


class InvocationGateway:
    """Single enforcement point for all tool invocations."""

    def __init__(
        self,
        registry: CapabilityRegistry,
        policy_engine: PolicyEngine,
        adapters: dict[str, BaseAdapter],
        post_guard: PostInvokeGuard,
        audit_logger: AuditLogger,
    ) -> None:
        self._registry = registry
        self._policy_engine = policy_engine
        self._adapters = adapters
        self._post_guard = post_guard
        self._audit_logger = audit_logger

    async def invoke(self, request: InvocationRequest) -> dict:
        """Execute one invocation request through policy and adapter layers."""

        start = perf_counter()

        try:
            capability = await self._registry.get(request.capability_id)
        except KeyError as exc:
            latency_ms = (perf_counter() - start) * 1000
            await self._audit_logger.log(
                identity=request.identity,
                capability=request.capability_id,
                args=request.arguments,
                decision="deny",
                latency_ms=latency_ms,
            )
            raise CapabilityNotFoundError(f"capability '{request.capability_id}' not registered") from exc

        decision = await self._policy_engine.evaluate(
            identity=request.identity,
            capability=capability,
            arguments=request.arguments,
        )
        if not decision.allowed:
            latency_ms = (perf_counter() - start) * 1000
            await self._audit_logger.log(
                identity=request.identity,
                capability=capability.id,
                args=request.arguments,
                decision="deny",
                latency_ms=latency_ms,
            )
            raise AuthorizationError(decision.reason or "denied")

        effective_args = decision.rewritten_args if decision.rewritten_args is not None else request.arguments
        adapter = self._adapters.get(capability.executor_type)
        if adapter is None:
            raise InvocationExecutionError(
                f"no adapter for executor_type '{capability.executor_type}'"
            )

        try:
            raw_result = await adapter.invoke(capability=capability, args=effective_args)
            processed_result = await self._post_guard.process(
                result=raw_result,
                capability=capability,
                identity=request.identity,
            )
        except Exception as exc:  # pragma: no cover - guarded and re-raised
            latency_ms = (perf_counter() - start) * 1000
            await self._audit_logger.log(
                identity=request.identity,
                capability=capability.id,
                args=effective_args,
                decision="allow",
                latency_ms=latency_ms,
            )
            raise InvocationExecutionError(str(exc)) from exc

        latency_ms = (perf_counter() - start) * 1000
        await self._audit_logger.log(
            identity=request.identity,
            capability=capability.id,
            args=effective_args,
            decision="allow",
            latency_ms=latency_ms,
        )

        return processed_result
