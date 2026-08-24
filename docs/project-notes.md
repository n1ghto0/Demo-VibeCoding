# project-notes

## 项目想法

本项目是一个“本地项目熟悉助手”。目标是帮助新成员快速了解一个陌生代码目录：它会统计文件数量和主要文件类型，查找 README、依赖文件和测试目录，推断可能使用的语言或框架，并生成 Markdown 概览报告。

## AI 协作过程

开发前先让 AI 阅读任务文件，拆分出 CLI、核心扫描器、MCP Server、Agent Loop、Skill、测试和文档几个部分。随后采用测试驱动方式，先写自动化测试，再实现核心扫描和报告生成逻辑。AI 提供了初始代码结构和测试方向，我负责确认技术栈为 Python、选择 `uv` 管理环境，并通过测试结果和 Git Diff 检查修改范围。

## 项目结构

- `main.py`：命令行入口，解析 `--project` 和 `--output`。
- `project_explorer/core.py`：核心模块，包含扫描、文档查找、报告生成、报告校验和 Loop。
- `mcp_server.py`：MCP Server，使用已安装 MCP v2 的 low-level Server API 暴露三个项目分析工具。
- `tests/test_project_explorer.py`：自动化测试。
- `README.md`：安装、启动、使用、测试和 MCP 说明。
- `SKILL.md`：快速熟悉新项目的方法说明。
- `docs/concepts.md`：MCP、Agent Loop、Skills 和 Vibe Coding 概念说明。

## 启动方式

安装依赖：

```bash
uv sync
```

运行 CLI：

```bash
uv run python main.py --project . --output project-summary.md
```

运行测试：

```bash
uv run pytest
```

启动 MCP 开发工具：

```bash
uv run mcp dev mcp_server.py
```

## 遇到的问题

本机默认 `python3` 是 3.9.6，不满足任务要求的 Python 3.11+。解决方式是使用 `uv` 创建项目虚拟环境，并由 `uv` 准备 Python 3.11.15。

第一次运行测试时，测试文件已经写好，但 `project_explorer` 包还不存在，出现 `ModuleNotFoundError`。这是测试驱动开发中的预期失败，随后补充核心模块实现，再次运行后测试通过。

## 本人完成的修正

- 明确使用 `uv` 管理 Python 3.11+，避免依赖系统默认 Python。
- 增加越界符号链接检查，防止扫描用户指定目录以外的文件。
- 调整 `.gitignore`，保留虚拟环境和缓存排除，同时允许提交任务要求的 `project-summary.md`。
- 将 MCP 的报告工具设计为返回 Markdown 字符串，不直接写文件，减少越权写入风险。
- 初始方案参考 FastMCP，但实际安装的 `mcp` 2.0.0 不包含 `mcp.server.fastmcp`，因此改为 low-level Server callback API，并增加 MCP 工具列表和报告生成测试。
