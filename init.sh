#!/usr/bin/env bash
set -euo pipefail

echo "==> Sync dependencies"
uv sync

echo "==> Run tests"
uv run pytest

echo "==> Generate project summary"
uv run python main.py --project . --output project-summary.md

echo "==> MCP tool invocation check"
uv run python -c "import asyncio, mcp_server; print('tools:', [tool.name for tool in asyncio.run(mcp_server.list_tools())]); print('scan_project:', asyncio.run(mcp_server.call_tool('scan_project', {'project_path': '.'}))[0].text[:160]); print('find_project_docs:', asyncio.run(mcp_server.call_tool('find_project_docs', {'project_path': '.'}))[0].text[:160]); print('generate_project_summary:', asyncio.run(mcp_server.call_tool('generate_project_summary', {'project_path': '.'}))[0].text[:160])"

echo "==> Git status"
git status --short --branch
