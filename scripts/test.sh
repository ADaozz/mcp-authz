#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if [ ! -d .venv ]; then
  python3 -m venv .venv
fi

# shellcheck source=/dev/null
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

export APP_HOST="${APP_HOST:-127.0.0.1}"
export APP_PORT="${APP_PORT:-8000}"
export MCP_SERVER_ENABLED="${MCP_SERVER_ENABLED:-true}"
export MCP_TRANSPORT_MODE="${MCP_TRANSPORT_MODE:-inprocess}"
export MCP_SERVER_COMMAND="${MCP_SERVER_COMMAND:-python3}"
export MCP_SERVER_ARGS="${MCP_SERVER_ARGS:--m app.examples.mcp_server}"

exec pytest -q
