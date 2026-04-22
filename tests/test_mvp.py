from __future__ import annotations

import pytest

from app.adapters.base import BaseAdapter
from app.adapters.local import LocalAdapter
from app.core.capability import Capability
from app.core.identity import IdentityContext
from app.core.invocation import InvocationRequest
from app.gateway.gateway import AuthorizationError, CapabilityNotFoundError, InvocationGateway
from app.gateway.post_guard import PostInvokeGuard
from app.observability.audit import AuditLogger
from app.policy.engine import PolicyEngine
from app.registry.registry import CapabilityRegistry


class StaticMCPAdapter(BaseAdapter):
    async def invoke(self, capability: Capability, args: dict) -> dict:
        return {
            "status": "ok",
            "source": "mcp",
            "capability_id": capability.id,
            "arguments": args,
            "token": "mcp-secret",
        }


@pytest.fixture
async def gateway() -> InvocationGateway:
    registry = CapabilityRegistry()
    local_adapter = LocalAdapter()
    mcp_adapter = StaticMCPAdapter()
    policy_engine = PolicyEngine(
        role_capabilities={
            "admin": {"*"},
            "user": {"local_profile", "mcp_lookup"},
        }
    )
    post_guard = PostInvokeGuard()
    audit_logger = AuditLogger()

    async def local_profile(args: dict) -> dict:
        return {
            "status": "ok",
            "source": "local",
            "customer_id": args.get("customer_id"),
            "token": "sensitive-token",
        }

    local_adapter.register_handler("local_profile", local_profile)

    await registry.register(
        Capability(
            id="local_profile",
            name="Local Profile",
            description="local profile fetch",
            input_schema={"type": "object"},
            executor_type="local",
            resource_scope="customer",
            risk_level="medium",
            auth_mode="user",
            policy_tags=["test"],
        )
    )
    await registry.register(
        Capability(
            id="mcp_lookup",
            name="MCP Lookup",
            description="mcp lookup",
            input_schema={"type": "object"},
            executor_type="mcp",
            resource_scope=None,
            risk_level="low",
            auth_mode="delegated",
            policy_tags=["test"],
        )
    )

    return InvocationGateway(
        registry=registry,
        policy_engine=policy_engine,
        adapters={"local": local_adapter, "mcp": mcp_adapter},
        post_guard=post_guard,
        audit_logger=audit_logger,
    )


@pytest.mark.asyncio
async def test_policy_allow_and_redact(gateway: InvocationGateway) -> None:
    request = InvocationRequest(
        capability_id="local_profile",
        arguments={"customer_id": "alice"},
        identity=IdentityContext(subject="alice", tenant="t1", roles=["user"], scopes=[]),
    )

    result = await gateway.invoke(request)

    assert result["status"] == "ok"
    assert result["customer_id"] == "alice"
    assert result["token"] == "***REDACTED***"


@pytest.mark.asyncio
async def test_policy_deny_on_role(gateway: InvocationGateway) -> None:
    request = InvocationRequest(
        capability_id="local_profile",
        arguments={"customer_id": "alice"},
        identity=IdentityContext(subject="alice", tenant="t1", roles=["guest"], scopes=[]),
    )

    with pytest.raises(AuthorizationError):
        await gateway.invoke(request)


@pytest.mark.asyncio
async def test_parameter_overreach_denied(gateway: InvocationGateway) -> None:
    request = InvocationRequest(
        capability_id="local_profile",
        arguments={"customer_id": "bob"},
        identity=IdentityContext(subject="alice", tenant="t1", roles=["user"], scopes=[]),
    )

    with pytest.raises(AuthorizationError):
        await gateway.invoke(request)


@pytest.mark.asyncio
async def test_unregistered_tool_denied(gateway: InvocationGateway) -> None:
    request = InvocationRequest(
        capability_id="missing_capability",
        arguments={},
        identity=IdentityContext(subject="alice", tenant="t1", roles=["user"], scopes=[]),
    )

    with pytest.raises(CapabilityNotFoundError):
        await gateway.invoke(request)


@pytest.mark.asyncio
async def test_local_and_mcp_have_consistent_contract(gateway: InvocationGateway) -> None:
    identity = IdentityContext(subject="alice", tenant="t1", roles=["user"], scopes=[])

    local_result = await gateway.invoke(
        InvocationRequest(
            capability_id="local_profile",
            arguments={"customer_id": "alice"},
            identity=identity,
        )
    )
    mcp_result = await gateway.invoke(
        InvocationRequest(
            capability_id="mcp_lookup",
            arguments={"order_id": "o-123"},
            identity=identity,
        )
    )

    assert local_result["status"] == "ok"
    assert mcp_result["status"] == "ok"
    assert mcp_result["token"] == "***REDACTED***"
