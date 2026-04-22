from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

pytest.importorskip("fastmcp")
pytest.importorskip("langchain_core")

from app.config import AppSettings
from app.main import create_app


@pytest.mark.asyncio
async def test_end_to_end_unified_governance() -> None:
    app = create_app(
        settings=AppSettings(
            mcp_server_enabled=True,
            mcp_transport_mode="inprocess",
            mcp_server_command="python3",
            mcp_server_args=["-m", "app.examples.mcp_server"],
            mcp_server_env={},
        )
    )

    async with app.router.lifespan_context(app):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
            capabilities_res = await client.get("/capabilities")
            assert capabilities_res.status_code == 200
            capability_ids = {item["id"] for item in capabilities_res.json()}
            assert "local_langchain.get_my_profile" in capability_ids
            assert "mcp.lookup_ticket" in capability_ids

            local_invoke_res = await client.post(
                "/invoke",
                json={
                    "capability_id": "local_langchain.get_my_profile",
                    "arguments": {"user_id": "alice"},
                    "identity": {
                        "subject": "alice",
                        "tenant": "t1",
                        "roles": ["user"],
                        "scopes": [],
                    },
                },
            )
            assert local_invoke_res.status_code == 200
            assert local_invoke_res.json()["result"]["status"] == "ok"

            mcp_invoke_res = await client.post(
                "/invoke",
                json={
                    "capability_id": "mcp.lookup_ticket",
                    "arguments": {"ticket_id": "T-123"},
                    "identity": {
                        "subject": "alice",
                        "tenant": "t1",
                        "roles": ["user"],
                        "scopes": [],
                    },
                },
            )
            assert mcp_invoke_res.status_code == 200
            assert mcp_invoke_res.json()["result"]["status"] == "ok"

            audit_res = await client.get("/audit")
            assert audit_res.status_code == 200
            audit_capabilities = [item["capability"] for item in audit_res.json()]
            assert "local_langchain.get_my_profile" in audit_capabilities
            assert "mcp.lookup_ticket" in audit_capabilities

            missing_res = await client.post(
                "/invoke",
                json={
                    "capability_id": "not_registered_tool",
                    "arguments": {},
                    "identity": {
                        "subject": "alice",
                        "tenant": "t1",
                        "roles": ["user"],
                        "scopes": [],
                    },
                },
            )
            assert missing_res.status_code == 404

            bypass_res = await client.post(
                "/invoke-direct",
                json={
                    "tool": "lookup_ticket",
                    "arguments": {"ticket_id": "T-123"},
                },
            )
            assert bypass_res.status_code == 404
