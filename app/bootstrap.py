from __future__ import annotations

from app.adapters.langchain import LangChainToolAdapter
from app.adapters.mcp import MCPAdapter
from app.registry.registry import CapabilityRegistry

DEFAULT_ROLE_CAPABILITIES: dict[str, set[str]] = {
    "admin": {"*"},
    "user": {
        "local_langchain.get_my_profile",
        "local_langchain.get_salary_record",
        "mcp.lookup_ticket",
    },
    "finance": {
        "local_langchain.get_my_profile",
        "local_langchain.get_salary_record",
        "mcp.lookup_ticket",
        "mcp.get_user_finance",
    },
    "support": {
        "local_langchain.get_my_profile",
        "mcp.lookup_ticket",
    },
}

_LOCAL_TOOL_METADATA: dict[str, dict] = {
    "get_my_profile": {
        "risk_level": "low",
        "auth_mode": "user",
        "policy_tags": ["local", "profile"],
        "resource_scope": "user",
    },
    "get_salary_record": {
        "risk_level": "high",
        "auth_mode": "user",
        "policy_tags": ["local", "salary", "sensitive"],
        "resource_scope": "user",
    },
}

_MCP_TOOL_METADATA: dict[str, dict] = {
    "lookup_ticket": {
        "risk_level": "low",
        "auth_mode": "delegated",
        "policy_tags": ["mcp", "ticket"],
        "resource_scope": None,
    },
    "get_user_finance": {
        "risk_level": "high",
        "auth_mode": "user",
        "policy_tags": ["mcp", "finance", "sensitive"],
        "resource_scope": "user",
    },
}


async def bootstrap_local_capabilities(
    registry: CapabilityRegistry,
    langchain_adapter: LangChainToolAdapter,
) -> list[str]:
    """Load local LangChain tools and register them into the common registry."""

    from app.examples.langchain_tools import get_langchain_tools

    registered: list[str] = []
    for tool_obj in get_langchain_tools():
        tool_name = str(getattr(tool_obj, "name", ""))
        if not tool_name:
            continue

        capability_id = f"local_langchain.{tool_name}"
        metadata = _LOCAL_TOOL_METADATA.get(
            tool_name,
            {
                "risk_level": "medium",
                "auth_mode": "user",
                "policy_tags": ["local_langchain"],
                "resource_scope": None,
            },
        )

        capability = langchain_adapter.tool_to_capability(
            tool_obj=tool_obj,
            capability_id=capability_id,
            risk_level=metadata["risk_level"],
            auth_mode=metadata["auth_mode"],
            policy_tags=metadata["policy_tags"],
            resource_scope=metadata["resource_scope"],
        )
        langchain_adapter.register_tool(capability_id=capability.id, tool_obj=tool_obj)
        await registry.register(capability)
        registered.append(capability.id)

    return registered


async def bootstrap_mcp_capabilities(
    registry: CapabilityRegistry,
    mcp_adapter: MCPAdapter,
) -> list[str]:
    """Discover MCP server tools and register them into the common registry."""

    capabilities = await mcp_adapter.list_capabilities(tool_metadata_overrides=_MCP_TOOL_METADATA)
    registered: list[str] = []
    for capability in capabilities:
        await registry.register(capability)
        registered.append(capability.id)
    return registered
