.PHONY: install run test lint mcp-server

install:
	bash scripts/dev.sh --install-only

run:
	bash scripts/dev.sh

test:
	bash scripts/test.sh

lint:
	bash -lc 'if [ ! -d .venv ]; then python3 -m venv .venv; fi; . .venv/bin/activate; python -m pip install -r requirements.txt >/dev/null; ruff check app tests; python -m compileall app tests'

mcp-server:
	bash -lc 'if [ ! -d .venv ]; then python3 -m venv .venv; fi; . .venv/bin/activate; python -m pip install -r requirements.txt >/dev/null; python -m app.examples.mcp_server'
