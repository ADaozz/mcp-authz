from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI

from app.adapters.local import LocalAdapter
from app.adapters.mcp import MCPAdapter
from app.api.routes import router
from app.core.capability import Capability
from app.gateway.exposure import ToolExposureFilter
from app.gateway.gateway import InvocationGateway
from app.gateway.post_guard import PostInvokeGuard
from app.observability.audit import AuditLogger
from app.policy.engine import PolicyEngine
from app.registry.registry import CapabilityRegistry

ROLE_CAPABILITIES = {
    "admin": {"*"},
    "user": {"health_check", "get_customer_profile"},
    "support": {"get_customer_profile", "mcp_lookup_order"},
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    registry = CapabilityRegistry()
    local_adapter = LocalAdapter()
    mcp_adapter = MCPAdapter()

    policy_engine = PolicyEngine(role_capabilities=ROLE_CAPABILITIES)
    exposure_filter = ToolExposureFilter(role_capabilities=ROLE_CAPABILITIES)
    post_guard = PostInvokeGuard()
    audit_logger = AuditLogger()

    gateway = InvocationGateway(
        registry=registry,
        policy_engine=policy_engine,
        adapters={"local": local_adapter, "mcp": mcp_adapter},
        post_guard=post_guard,
        audit_logger=audit_logger,
    )

    app.state.registry = registry
    app.state.gateway = gateway
    app.state.exposure_filter = exposure_filter
    app.state.audit_logger = audit_logger

    await _bootstrap_capabilities(registry=registry, local_adapter=local_adapter)
    yield


async def _bootstrap_capabilities(registry: CapabilityRegistry, local_adapter: LocalAdapter) -> None:
    async def health_check(_: dict[str, Any]) -> dict[str, Any]:
        return {"status": "ok", "source": "local"}

    async def get_customer_profile(args: dict[str, Any]) -> dict[str, Any]:
        return {
            "status": "ok",
            "customer_id": args.get("customer_id"),
            "name": "Demo Customer",
            "token": "internal-token",
        }

    local_adapter.register_handler("health_check", health_check)
    local_adapter.register_handler("get_customer_profile", get_customer_profile)

    await registry.register(
        Capability(
            id="health_check",
            name="Health Check",
            description="Service health probe",
            input_schema={"type": "object", "properties": {}},
            executor_type="local",
            resource_scope=None,
            risk_level="low",
            auth_mode="service",
            policy_tags=["ops"],
        )
    )
    await registry.register(
        Capability(
            id="get_customer_profile",
            name="Get Customer Profile",
            description="Returns current user's customer profile",
            input_schema={
                "type": "object",
                "properties": {"customer_id": {"type": "string"}},
                "required": ["customer_id"],
            },
            executor_type="local",
            resource_scope="customer",
            risk_level="medium",
            auth_mode="user",
            policy_tags=["customer", "pii"],
        )
    )
    await registry.register(
        Capability(
            id="mcp_lookup_order",
            name="MCP Lookup Order",
            description="Mock MCP order lookup",
            input_schema={
                "type": "object",
                "properties": {"order_id": {"type": "string"}},
                "required": ["order_id"],
            },
            executor_type="mcp",
            resource_scope=None,
            risk_level="medium",
            auth_mode="delegated",
            policy_tags=["order", "mcp"],
        )
    )


def create_app() -> FastAPI:
    app = FastAPI(title="mcp-authz", lifespan=lifespan)
    app.include_router(router)
    return app


app = create_app()
