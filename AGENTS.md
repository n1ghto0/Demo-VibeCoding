# Agent Harness

This repository is a Python Vibe Coding practice project. Agents must treat the repository files as the source of truth and keep session state current.

## Startup

1. Read `codex-progress.md`.
2. Read `feature_list.json`.
3. Read `session-handoff.md` if present.
4. Read `README.md` for project commands and architecture.
5. Run `git status --short --branch` before making changes.

## Scope Rules

- Work on one feature or fix at a time.
- Do not rewrite unrelated project structure.
- Do not read outside user-provided project paths when changing scanner or MCP behavior.
- Do not commit secrets, tokens, virtual environments, caches, or generated dependency folders.
- Preserve the CLI contract: `uv run python main.py --project <path> --output <file>`.

## Verification Gate

Before claiming completion, run:

```bash
./init.sh
```

If `init.sh` cannot run, record the reason and run the equivalent commands manually:

```bash
uv sync
uv run pytest
uv run python main.py --project . --output project-summary.md
uv run python -c "import mcp_server; import asyncio; print([tool.name for tool in asyncio.run(mcp_server.list_tools())])"
git status --short --branch
```

## End Of Session

1. Update `codex-progress.md` with what changed, verification evidence, known gaps, and next steps.
2. Update `session-handoff.md` with active focus, touched files, blockers, and next step.
3. Update `feature_list.json` if feature status changed.
4. Leave `git status --short --branch` clean when changes are committed, or clearly document uncommitted files.
