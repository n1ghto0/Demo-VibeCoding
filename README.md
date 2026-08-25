# 本地项目熟悉助手

这是一个 Python 命令行练习项目，用于帮助新成员快速了解一个本地代码项目。程序会扫描指定目录，统计主要文件类型，查找 README、依赖文件和测试目录，推断可能的语言或框架，并生成带简体中文说明的 Markdown 项目概览报告。

## 环境版本

本项目使用 `uv` 管理 Python 版本和依赖。

| 工具 | 验证命令 | 当前版本 |
| --- | --- | --- |
| Git | `git --version` | `git version 2.54.0` |
| Python | `uv run python --version` | `Python 3.11.15` |
| uv | `uv --version` | `uv 0.11.14` |
| VS Code | `code --version` | `1.134.0` |
| Codex | `codex --version` | `codex-cli 0.149.1` |

不要把个人密钥、Token、账号密码或本地虚拟环境提交到仓库。

## 安装

```bash
uv sync
```

如果本机没有 Python 3.11，`uv` 会按照 `.python-version` 准备项目所需版本。

## 使用

扫描当前项目并生成报告：

```bash
uv run python main.py --project . --output project-summary.md
```

扫描其他本地项目：

```bash
uv run python main.py --project /path/to/project --output project-summary.md
```

## 测试

```bash
uv run pytest
```

当前 16 条测试覆盖文件统计、排除目录、文档查找、技术栈推断、中文报告章节和注释校验、非法路径、越界符号链接、Loop 失败场景、MCP 三个工具实际调用、MCP 参数边界和 MCP schema 序列化。

完整交付验证：

```bash
./init.sh
```

该脚本会依次执行依赖同步、自动化测试、CLI 报告生成、MCP 三个工具实际调用检查和 Git 状态检查。

## MCP Server

启动 MCP 开发工具：

```bash
uv run mcp dev mcp_server.py
```

也可以直接通过 stdio 启动：

```bash
uv run python mcp_server.py
```

MCP Server 暴露三个工具：

- `scan_project(project_path: str)`：扫描项目并返回基本信息。
- `find_project_docs(project_path: str)`：查找 README、依赖文件、主要文档和测试目录。
- `generate_project_summary(project_path: str)`：生成 Markdown 报告文本。

三个 MCP 工具都只接收 `project_path` 参数；额外参数或空路径会被拒绝，避免工具退化成任意文件读取接口。

快速验证三个 MCP 工具已经被实际调用：

```bash
uv run python -c "import asyncio, mcp_server; print(asyncio.run(mcp_server.call_tool('scan_project', {'project_path': '.'}))[0].text[:500])"
uv run python -c "import asyncio, mcp_server; print(asyncio.run(mcp_server.call_tool('find_project_docs', {'project_path': '.'}))[0].text[:500])"
uv run python -c "import asyncio, mcp_server; print(asyncio.run(mcp_server.call_tool('generate_project_summary', {'project_path': '.'}))[0].text[:500])"
```

项目验证脚本 `./init.sh` 也会执行 MCP tool invocation check：先列出三个工具，再分别调用三个工具并打印结果片段。

## 项目结构

```text
.
├── docs/
│   ├── concepts.md
│   ├── project-notes.md
│   ├── vibe-coding-notes.md
│   └── 刘远帅-Demo-VibeCoding-演示视频-第一周-825.mp4
├── main.py
├── mcp_server.py
├── project_explorer/
│   ├── __init__.py
│   └── core.py
├── tests/
│   ├── test_mcp_server.py
│   └── test_project_explorer.py
├── AGENTS.md
├── README.md
├── SKILL.md
├── codex-progress.md
├── feature_list.json
├── init.sh
├── session-handoff.md
└── project-summary.md
```

入口是 `main.py`。核心逻辑在 `project_explorer/core.py`，MCP 包装层在 `mcp_server.py`，测试在 `tests/`。

任务交付说明集中在 `docs/`：概念研究见 `docs/concepts.md`，项目过程见 `docs/project-notes.md`，AI 协作记录见 `docs/vibe-coding-notes.md`，演示视频见 `docs/刘远帅-Demo-VibeCoding-演示视频-第一周-825.mp4`。根目录保留运行入口、harness 状态和必要说明文件。

## 交付文件路径

| 交付物 | 文件路径 |
| --- | --- |
| 完整源代码 | `main.py`、`mcp_server.py`、`project_explorer/` |
| 自动化测试 | `tests/test_project_explorer.py`、`tests/test_mcp_server.py` |
| README | `README.md` |
| 项目笔记 | `docs/project-notes.md` |
| 概念说明 | `docs/concepts.md` |
| Skill | `SKILL.md` |
| Vibe Coding 记录 | `docs/vibe-coding-notes.md` |
| 程序生成报告 | `project-summary.md` |
| 演示视频 | `docs/刘远帅-Demo-VibeCoding-演示视频-第一周-825.mp4` |
| 验证脚本 | `init.sh` |

## 数据流

CLI 读取 `--project` 和 `--output` 参数，调用 `run_analysis_loop()`。Loop 先调用 `scan_project()` 获取文件统计和技术栈线索，再调用 `find_project_docs()` 补充文档、依赖和测试目录信息，随后由 `generate_project_summary()` 生成 Markdown，最后通过 `validate_report()` 校验必要章节并写入输出文件。

## 安全边界

- 默认跳过 `.git`、`.venv`、`node_modules`、`dist`、`build`、`__pycache__`、`.pytest_cache`。
- 不跟随解析后位于项目目录外的符号链接。
- MCP 工具只基于用户传入的 `project_path` 读取信息，不提供 `file_path` 或任意文件读取参数。
- MCP 调用入口会拒绝额外参数、缺失路径和空路径。
- MCP 的报告工具返回 Markdown 字符串，不写入文件，避免远程调用造成越权写入。

## 验收标准对照

| 验收项 | 当前交付 |
| --- | --- |
| 开发环境可用 | README 记录 Git、Python 3.11.15、uv、VS Code、Codex 的验证命令和版本。 |
| 能说明项目用途、入口、目录和运行方式 | README 的项目结构、数据流、安装、使用和测试章节覆盖这些内容。 |
| 能扫描目录并生成有效报告 | `main.py` 调用 `run_analysis_loop()`，生成带简体中文说明的 `project-summary.md`。 |
| 三个 MCP Tool 可调用且不能越权读取 | `init.sh` 实际调用三个 MCP Tool；测试覆盖参数边界和越界符号链接跳过。 |
| Loop 有最大步数和停止条件 | `run_analysis_loop()` 最多 5 步，区分 completed、failed、timeout。 |
| `SKILL.md` 可指导项目熟悉流程 | `SKILL.md` 包含适用场景、步骤、优先文件、建议命令、安全限制和完成标准。 |
| 自动化测试不少于 5 条且全部通过 | 当前 16 条测试，`./init.sh` 会完整运行。 |
| 能解释 AI 代码和本人修正 | `docs/project-notes.md` 和 `docs/vibe-coding-notes.md` 记录实现说明、问题和修正。 |

## 打包说明

提交交付前已清理调试图片、日报、原始任务书和本地缓存目录。仓库中保留的是运行、验证和验收说明所需文件。演示视频已压缩为 H.264/AAC，约 3 分 51 秒，大小约 8 MB，便于随仓库提交和上传。

## 演示脚本提纲

1. 展示 README 中的环境版本和安装命令。
2. 运行 `uv run pytest`，说明 16 条自动化测试覆盖点。
3. 运行 `uv run python main.py --project . --output project-summary.md`。
4. 打开 `project-summary.md`，说明项目名称、文件统计、文档、依赖、测试和技术栈推断。
5. 运行 `./init.sh` 中的 MCP tool invocation check，说明三个 MCP Tool 不只是注册名称，而是被实际调用。
6. 说明 MCP 参数边界、越界符号链接跳过、Loop 最大 5 步停止条件和 `SKILL.md` 的用途。
7. 演示视频文件位于 `docs/刘远帅-Demo-VibeCoding-演示视频-第一周-825.mp4`，时长约 3 分 51 秒。
