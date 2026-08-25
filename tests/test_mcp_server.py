from pathlib import Path
import json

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
async def test_mcp_tool_schemas_serialize_with_protocol_field_name() -> None:
    tools = await mcp_server.list_tools()

    for tool in tools:
        dumped = tool.model_dump(by_alias=True)
        assert "inputSchema" in dumped
        assert dumped["inputSchema"]["properties"]["project_path"]["type"] == "string"


@pytest.mark.anyio
async def test_mcp_generate_project_summary_returns_markdown(tmp_path: Path) -> None:
    write_file(tmp_path / "README.md", "# Demo")
    write_file(tmp_path / "pyproject.toml", "[project]\nname='demo'")

    content = await mcp_server.call_tool("generate_project_summary", {"project_path": str(tmp_path)})

    assert len(content) == 1
    assert "# 项目概览报告" in content[0].text
    assert "## 依赖文件" in content[0].text


@pytest.mark.anyio
async def test_mcp_tools_call_all_three_project_capabilities(tmp_path: Path) -> None:
    write_file(tmp_path / "README.md", "# Demo")
    write_file(tmp_path / "pyproject.toml", "[project]\nname='demo'")
    write_file(tmp_path / "tests" / "test_demo.py", "def test_demo(): pass")

    scan_content = await mcp_server.call_tool("scan_project", {"project_path": str(tmp_path)})
    docs_content = await mcp_server.call_tool("find_project_docs", {"project_path": str(tmp_path)})
    summary_content = await mcp_server.call_tool("generate_project_summary", {"project_path": str(tmp_path)})

    scan_payload = json.loads(scan_content[0].text)
    docs_payload = json.loads(docs_content[0].text)
    assert scan_payload["project_name"] == tmp_path.name
    assert docs_payload["readmes"] == ["README.md"]
    assert "# 项目概览报告" in summary_content[0].text


@pytest.mark.anyio
async def test_mcp_tool_rejects_non_project_path_arguments(tmp_path: Path) -> None:
    write_file(tmp_path / "README.md", "# Demo")

    with pytest.raises(ValueError, match="Only project_path"):
        await mcp_server.call_tool(
            "scan_project",
            {"project_path": str(tmp_path), "file_path": "/outside/secret.txt"},
        )


@pytest.mark.anyio
async def test_mcp_tool_requires_explicit_project_path() -> None:
    with pytest.raises(ValueError, match="project_path is required"):
        await mcp_server.call_tool("scan_project", {})

    with pytest.raises(ValueError, match="project_path is required"):
        await mcp_server.call_tool("scan_project", {"project_path": ""})


@pytest.mark.anyio
async def test_mcp_scan_project_skips_symlink_outside_authorized_directory(tmp_path: Path) -> None:
    outside = tmp_path.parent / "outside-secret.txt"
    outside.write_text("secret", encoding="utf-8")
    write_file(tmp_path / "README.md", "# Demo")
    (tmp_path / "outside-link.txt").symlink_to(outside)

    content = await mcp_server.call_tool("scan_project", {"project_path": str(tmp_path)})

    payload = json.loads(content[0].text)
    assert payload["file_count"] == 1
    assert any("outside project" in warning for warning in payload["warnings"])
