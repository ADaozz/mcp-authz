from __future__ import annotations

import pytest

pytest.importorskip("langchain_core")

from app.adapters.langchain import LangChainToolAdapter
from app.bootstrap import bootstrap_local_capabilities
from app.core.identity import IdentityContext
from app.core.invocation import InvocationRequest
from app.gateway.gateway import AuthorizationError, InvocationGateway
from app.gateway.post_guard import PostInvokeGuard
from app.observability.audit import AuditLogger
from app.policy.engine import PolicyEngine
from app.registry.registry import CapabilityRegistry


@pytest.fixture
async def setup_langchain_stack() -> tuple[CapabilityRegistry, InvocationGateway]:
    registry = CapabilityRegistry()
    adapter = LangChainToolAdapter()
    await bootstrap_local_capabilities(registry=registry, langchain_adapter=adapter)

    policy_engine = PolicyEngine(
        role_capabilities={
            "admin": {"*"},
            "user": {
                "local_langchain.get_my_profile",
                "local_langchain.get_salary_record",
            },
        }
    )
    gateway = InvocationGateway(
        registry=registry,
        policy_engine=policy_engine,
        adapters={"local_langchain": adapter},
        post_guard=PostInvokeGuard(),
        audit_logger=AuditLogger(),
    )
    return registry, gateway


@pytest.mark.asyncio
async def test_registered_langchain_tools_visible(setup_langchain_stack: tuple[CapabilityRegistry, InvocationGateway]) -> None:
    registry, _ = setup_langchain_stack

    capabilities = await registry.list()
    capability_ids = {cap.id for cap in capabilities}

    assert "local_langchain.get_my_profile" in capability_ids
    assert "local_langchain.get_salary_record" in capability_ids


@pytest.mark.asyncio
async def test_allowed_user_invokes_langchain_tool(setup_langchain_stack: tuple[CapabilityRegistry, InvocationGateway]) -> None:
    _, gateway = setup_langchain_stack

    result = await gateway.invoke(
        InvocationRequest(
            capability_id="local_langchain.get_my_profile",
            arguments={"user_id": "alice"},
            identity=IdentityContext(subject="alice", tenant="t1", roles=["user"], scopes=[]),
        )
    )

    assert result["status"] == "ok"
    assert result["user_id"] == "alice"


@pytest.mark.asyncio
async def test_non_self_langchain_invocation_is_denied(setup_langchain_stack: tuple[CapabilityRegistry, InvocationGateway]) -> None:
    _, gateway = setup_langchain_stack

    with pytest.raises(AuthorizationError):
        await gateway.invoke(
            InvocationRequest(
                capability_id="local_langchain.get_my_profile",
                arguments={"user_id": "bob"},
                identity=IdentityContext(subject="alice", tenant="t1", roles=["user"], scopes=[]),
            )
        )


@pytest.mark.asyncio
async def test_sensitive_langchain_result_is_redacted(setup_langchain_stack: tuple[CapabilityRegistry, InvocationGateway]) -> None:
    _, gateway = setup_langchain_stack

    result = await gateway.invoke(
        InvocationRequest(
            capability_id="local_langchain.get_salary_record",
            arguments={"user_id": "alice"},
            identity=IdentityContext(subject="alice", tenant="t1", roles=["user"], scopes=[]),
        )
    )

    assert result["salary"] == "***REDACTED***"
    assert result["ssn_masked"] == "***REDACTED***"
    assert result["email"] == "***REDACTED***"
