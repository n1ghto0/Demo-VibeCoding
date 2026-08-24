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
    return [
        types.Tool(
            name="scan_project",
            description="Scan a user-specified project directory and return basic project information.",
            inputSchema=PROJECT_PATH_SCHEMA,
        ),
        types.Tool(
            name="find_project_docs",
            description="Find README files, dependency files, documents, and test directories.",
            inputSchema=PROJECT_PATH_SCHEMA,
        ),
        types.Tool(
            name="generate_project_summary",
            description="Generate a Markdown project overview without writing files.",
            inputSchema=PROJECT_PATH_SCHEMA,
        ),
    ]


async def call_tool(name: str, arguments: dict[str, Any]) -> list[types.TextContent]:
    project_path = str(arguments.get("project_path", ""))
    if name == "scan_project":
        return [_json_response(scan_project(project_path))]
    if name == "find_project_docs":
        return [_json_response(find_project_docs(project_path))]
    if name == "generate_project_summary":
        return [types.TextContent(type="text", text=generate_project_summary(project_path))]
    raise ValueError(f"Unknown tool: {name}")


async def _on_list_tools(_ctx: Any, _params: Any) -> types.ListToolsResult:
    return types.ListToolsResult(tools=await list_tools())


async def _on_call_tool(_ctx: Any, params: Any) -> types.CallToolResult:
    content = await call_tool(params.name, dict(params.arguments or {}))
    return types.CallToolResult(content=content)


app = Server(
    "Project Familiarization Assistant",
    on_list_tools=_on_list_tools,
    on_call_tool=_on_call_tool,
)


def scan_project(project_path: str) -> dict[str, Any]:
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


def _json_response(payload: dict[str, Any]) -> types.TextContent:
    return types.TextContent(type="text", text=json.dumps(payload, ensure_ascii=False, indent=2))


async def run() -> None:
    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())


if __name__ == "__main__":
    import anyio

    anyio.run(run)
