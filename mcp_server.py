from __future__ import annotations

import json
from typing import Any

import mcp.types as types
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server
from project_explorer.core import find_project_docs as find_docs
from project_explorer.core import generate_project_summary as build_summary
from project_explorer.core import scan_project as scan


PROJECT_PATH_SCHEMA: dict[str, Any] = {
    # MCP 工具统一只接收一个 project_path，权限边界由核心扫描函数继续校验。
    "type": "object",
    "properties": {
        "project_path": {
            "type": "string",
            "description": "Local project directory to inspect.",
        }
    },
    "required": ["project_path"],
    "additionalProperties": False,
}

async def list_tools() -> list[types.Tool]:
    # 录制时可运行 smoke check，证明 MCP Server 暴露了任务书要求的三个工具。
    return [
        types.Tool(
            name="scan_project",
            description="Scan a user-specified project directory and return basic project information.",
            input_schema=PROJECT_PATH_SCHEMA,
        ),
        types.Tool(
            name="find_project_docs",
            description="Find README files, dependency files, documents, and test directories.",
            input_schema=PROJECT_PATH_SCHEMA,
        ),
        types.Tool(
            name="generate_project_summary",
            description="Generate a Markdown project overview without writing files.",
            input_schema=PROJECT_PATH_SCHEMA,
        ),
    ]


async def call_tool(name: str, arguments: dict[str, Any]) -> list[types.ContentBlock]:
    project_path = _require_project_path(arguments)
    if name == "scan_project":
        # MCP 工具入口只接受 project_path，避免变成任意文件读取接口。
        return [_json_response(scan_project(project_path))]
    if name == "find_project_docs":
        return [_json_response(find_project_docs(project_path))]
    if name == "generate_project_summary":
        # 报告工具返回 Markdown 字符串，不直接写文件，降低远程调用的写入风险。
        return [types.TextContent(type="text", text=generate_project_summary(project_path))]
    raise ValueError(f"Unknown tool: {name}")


async def _on_list_tools(_ctx: Any, _params: Any) -> types.ListToolsResult:
    return types.ListToolsResult(tools=await list_tools())


async def _on_call_tool(_ctx: Any, params: Any) -> types.CallToolResult:
    content = await call_tool(params.name, dict(params.arguments or {}))
    return types.CallToolResult(content=content)


app = Server(
    # low-level Server 回调写法适配当前安装的 mcp 2.0.0。
    "Project Familiarization Assistant",
    on_list_tools=_on_list_tools,
    on_call_tool=_on_call_tool,
)


def scan_project(project_path: str) -> dict[str, Any]:
    # dataclass 结果转换成 JSON 友好的 dict，方便 MCP 客户端展示。
    result = scan(project_path)
    return {
        "project_name": result.project_name,
        "root_path": result.root_path,
        "file_count": result.file_count,
        "file_types": result.file_types,
        "likely_stack": result.likely_stack,
        "warnings": result.warnings,
    }


def find_project_docs(project_path: str) -> dict[str, Any]:
    result = find_docs(project_path)
    return {
        "readmes": result.readmes,
        "dependency_files": result.dependency_files,
        "test_directories": result.test_directories,
        "documents": result.documents,
        "warnings": result.warnings,
    }


def generate_project_summary(project_path: str) -> str:
    return build_summary(project_path)


def _require_project_path(arguments: dict[str, Any]) -> str:
    extra_keys = set(arguments) - {"project_path"}
    if extra_keys:
        raise ValueError("Only project_path is allowed for MCP project tools.")
    project_path = arguments.get("project_path")
    if not isinstance(project_path, str) or not project_path.strip():
        raise ValueError("project_path is required for MCP project tools.")
    return project_path


def _json_response(payload: dict[str, Any]) -> types.TextContent:
    return types.TextContent(type="text", text=json.dumps(payload, ensure_ascii=False, indent=2))


async def run() -> None:
    # stdio 模式用于 uv run python mcp_server.py 或 MCP 客户端启动。
    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())


if __name__ == "__main__":
    import anyio

    anyio.run(run)
