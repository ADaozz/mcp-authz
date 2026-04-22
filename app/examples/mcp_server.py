from __future__ import annotations

from fastmcp import FastMCP


def create_mcp_server() -> FastMCP:
    """Build and return the example MCP server with two tools."""

    mcp = FastMCP("mcp-authz-example-server")

    @mcp.tool
    async def lookup_ticket(ticket_id: str) -> dict:
        """Lookup one support ticket."""

        return {
            "status": "ok",
            "ticket_id": ticket_id,
            "state": "open",
            "priority": "medium",
            "source": "mcp_server",
        }

    @mcp.tool
    async def get_user_finance(user_id: str) -> dict:
        """Return sensitive user finance data."""

        return {
            "status": "ok",
            "user_id": user_id,
            "salary": 245000,
            "ssn_masked": "***-**-8899",
            "email": f"{user_id}@example.com",
            "source": "mcp_server",
        }

    return mcp


def main() -> None:
    """Run local MCP example server over stdio for manual verification."""

    create_mcp_server().run(transport="stdio", show_banner=False)


if __name__ == "__main__":
    main()
