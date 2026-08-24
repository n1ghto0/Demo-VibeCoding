#!/usr/bin/env bash
set -euo pipefail

echo "==> Sync dependencies"
uv sync

echo "==> Run tests"
uv run pytest

echo "==> Generate project summary"
uv run python main.py --project . --output project-summary.md

echo "==> MCP smoke check"
uv run python -c "import mcp_server; import asyncio; print([tool.name for tool in asyncio.run(mcp_server.list_tools())])"

echo "==> Git status"
git status --short --branch

