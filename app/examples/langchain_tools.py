from __future__ import annotations

from langchain_core.tools import tool

_PROFILE_DB: dict[str, dict] = {
    "alice": {"name": "Alice", "department": "engineering", "email": "alice@example.com"},
    "bob": {"name": "Bob", "department": "finance", "email": "bob@example.com"},
}

_FINANCE_DB: dict[str, dict] = {
    "alice": {"salary": 180000, "ssn_masked": "***-**-1001", "email": "alice@example.com"},
    "bob": {"salary": 220000, "ssn_masked": "***-**-1002", "email": "bob@example.com"},
}


@tool
def get_my_profile(user_id: str) -> dict:
    """Return profile data for the requested user_id.

    Authorization (self-scope) is enforced by PolicyEngine in the invocation layer.
    """

    row = _PROFILE_DB.get(user_id, {"name": "Unknown", "department": "unknown", "email": "unknown@example.com"})
    return {
        "status": "ok",
        "user_id": user_id,
        "name": row["name"],
        "department": row["department"],
        "email": row["email"],
        "source": "local_langchain",
    }


@tool
def get_salary_record(user_id: str) -> dict:
    """Return sensitive compensation record for the requested user_id."""

    row = _FINANCE_DB.get(user_id, {"salary": 0, "ssn_masked": "***-**-0000", "email": "unknown@example.com"})
    return {
        "status": "ok",
        "user_id": user_id,
        "salary": row["salary"],
        "ssn_masked": row["ssn_masked"],
        "email": row["email"],
        "source": "local_langchain",
    }


def get_langchain_tools() -> list:
    """Return all LangChain tools exposed by this service."""

    return [get_my_profile, get_salary_record]
