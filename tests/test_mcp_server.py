from pathlib import Path

import pytest

import mcp_server


def write_file(path: Path, content: str = "content") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


@pytest.mark.anyio
async def test_mcp_server_lists_three_project_tools() -> None:
    tools = await mcp_server.list_tools()

    assert [tool.name for tool in tools] == [
        "scan_project",
        "find_project_docs",
        "generate_project_summary",
    ]


@pytest.mark.anyio
async def test_mcp_generate_project_summary_returns_markdown(tmp_path: Path) -> None:
    write_file(tmp_path / "README.md", "# Demo")
    write_file(tmp_path / "pyproject.toml", "[project]\nname='demo'")

    content = await mcp_server.call_tool("generate_project_summary", {"project_path": str(tmp_path)})

    assert len(content) == 1
    assert "# Project Summary" in content[0].text
    assert "## Dependencies" in content[0].text
