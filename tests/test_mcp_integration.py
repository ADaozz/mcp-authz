from __future__ import annotations

import pytest

pytest.importorskip("fastmcp")

from app.adapters.mcp import MCPAdapter
from app.bootstrap import bootstrap_mcp_capabilities
from app.core.identity import IdentityContext
from app.core.invocation import InvocationRequest
from app.gateway.gateway import AuthorizationError, InvocationGateway
from app.gateway.post_guard import PostInvokeGuard
from app.observability.audit import AuditLogger
from app.policy.engine import PolicyEngine
from app.registry.registry import CapabilityRegistry


@pytest.fixture
async def setup_mcp_stack() -> tuple[CapabilityRegistry, InvocationGateway]:
    registry = CapabilityRegistry()
    mcp_adapter = MCPAdapter(
        command="python3",
        args=["-m", "app.examples.mcp_server"],
        env={},
        transport_mode="inprocess",
    )
    await bootstrap_mcp_capabilities(registry=registry, mcp_adapter=mcp_adapter)

    policy_engine = PolicyEngine(
        role_capabilities={
            "admin": {"*"},
            "finance": {"mcp.lookup_ticket", "mcp.get_user_finance"},
        }
    )
    gateway = InvocationGateway(
        registry=registry,
        policy_engine=policy_engine,
        adapters={"mcp": mcp_adapter},
        post_guard=PostInvokeGuard(),
        audit_logger=AuditLogger(),
    )
    return registry, gateway


@pytest.mark.asyncio
async def test_mcp_tools_discovered_and_registered(setup_mcp_stack: tuple[CapabilityRegistry, InvocationGateway]) -> None:
    registry, _ = setup_mcp_stack

    capabilities = await registry.list()
    capability_ids = {cap.id for cap in capabilities}

    assert "mcp.lookup_ticket" in capability_ids
    assert "mcp.get_user_finance" in capability_ids


@pytest.mark.asyncio
async def test_mcp_allowed_call_success(setup_mcp_stack: tuple[CapabilityRegistry, InvocationGateway]) -> None:
    _, gateway = setup_mcp_stack

    result = await gateway.invoke(
        InvocationRequest(
            capability_id="mcp.lookup_ticket",
            arguments={"ticket_id": "T-42"},
            identity=IdentityContext(subject="alice", tenant="t1", roles=["finance"], scopes=[]),
        )
    )

    assert result["status"] == "ok"
    assert result["ticket_id"] == "T-42"


@pytest.mark.asyncio
async def test_mcp_parameter_overreach_denied(setup_mcp_stack: tuple[CapabilityRegistry, InvocationGateway]) -> None:
    _, gateway = setup_mcp_stack

    with pytest.raises(AuthorizationError):
        await gateway.invoke(
            InvocationRequest(
                capability_id="mcp.get_user_finance",
                arguments={"user_id": "bob"},
                identity=IdentityContext(subject="alice", tenant="t1", roles=["finance"], scopes=[]),
            )
        )


@pytest.mark.asyncio
async def test_mcp_sensitive_response_is_redacted(setup_mcp_stack: tuple[CapabilityRegistry, InvocationGateway]) -> None:
    _, gateway = setup_mcp_stack

    result = await gateway.invoke(
        InvocationRequest(
            capability_id="mcp.get_user_finance",
            arguments={"user_id": "alice"},
            identity=IdentityContext(subject="alice", tenant="t1", roles=["finance"], scopes=[]),
        )
    )

    assert result["salary"] == "***REDACTED***"
    assert result["ssn_masked"] == "***REDACTED***"
    assert result["email"] == "***REDACTED***"
