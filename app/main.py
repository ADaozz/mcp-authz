from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.adapters.langchain import LangChainToolAdapter
from app.adapters.local import LocalAdapter
from app.adapters.mcp import MCPAdapter
from app.api.routes import router
from app.bootstrap import (
    DEFAULT_ROLE_CAPABILITIES,
    bootstrap_local_capabilities,
    bootstrap_mcp_capabilities,
)
from app.config import AppSettings
from app.gateway.exposure import ToolExposureFilter
from app.gateway.gateway import InvocationGateway
from app.gateway.post_guard import PostInvokeGuard
from app.observability.audit import AuditLogger
from app.policy.engine import PolicyEngine
from app.registry.registry import CapabilityRegistry


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize and wire runtime dependencies."""

    settings: AppSettings = app.state.settings

    registry = CapabilityRegistry()
    local_adapter = LocalAdapter()
    langchain_adapter = LangChainToolAdapter()

    adapters = {
        "local": local_adapter,
        "local_langchain": langchain_adapter,
    }

    mcp_adapter: MCPAdapter | None = None
    if settings.mcp_server_enabled:
        mcp_adapter = MCPAdapter(
            command=settings.mcp_server_command,
            args=settings.mcp_server_args,
            env=settings.mcp_server_env,
            capability_prefix="mcp",
            transport_mode=settings.mcp_transport_mode,
        )
        adapters["mcp"] = mcp_adapter

    policy_engine = PolicyEngine(role_capabilities=DEFAULT_ROLE_CAPABILITIES)
    exposure_filter = ToolExposureFilter(role_capabilities=DEFAULT_ROLE_CAPABILITIES)
    post_guard = PostInvokeGuard()
    audit_logger = AuditLogger()

    gateway = InvocationGateway(
        registry=registry,
        policy_engine=policy_engine,
        adapters=adapters,
        post_guard=post_guard,
        audit_logger=audit_logger,
    )

    app.state.registry = registry
    app.state.gateway = gateway
    app.state.exposure_filter = exposure_filter
    app.state.audit_logger = audit_logger

    await bootstrap_local_capabilities(registry=registry, langchain_adapter=langchain_adapter)
    if settings.mcp_server_enabled and mcp_adapter is not None:
        await bootstrap_mcp_capabilities(registry=registry, mcp_adapter=mcp_adapter)

    yield


def create_app(settings: AppSettings | None = None) -> FastAPI:
    """Create configured FastAPI application."""

    resolved_settings = settings or AppSettings.from_env()
    app = FastAPI(title="mcp-authz", lifespan=lifespan)
    app.state.settings = resolved_settings
    app.include_router(router)
    return app


app = create_app()
