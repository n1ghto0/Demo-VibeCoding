# 本地项目熟悉助手

这是一个 Python 命令行练习项目，用于帮助新成员快速了解一个本地代码项目。程序会扫描指定目录，统计主要文件类型，查找 README、依赖文件和测试目录，推断可能的语言或框架，并生成 Markdown 项目概览报告。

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

当前 11 条测试覆盖文件统计、排除目录、文档查找、技术栈推断、报告章节校验、非法路径、越界符号链接、Loop 失败场景、MCP 工具输出和 MCP schema 序列化。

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

## 项目结构

```text
.
├── docs/
│   ├── concepts.md
│   ├── project-notes.md
│   ├── vibe-coding-notes.md
│   ├── VibeCoding实践任务.md
│   └── 刘远帅-Demo-VibeCoding-演示视频.mp4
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

任务交付说明集中在 `docs/`：概念研究见 `docs/concepts.md`，项目过程见 `docs/project-notes.md`，AI 协作记录见 `docs/vibe-coding-notes.md`，原始任务书见 `docs/VibeCoding实践任务.md`。根目录保留运行入口、harness 状态和必要说明文件。

## 数据流

CLI 读取 `--project` 和 `--output` 参数，调用 `run_analysis_loop()`。Loop 先调用 `scan_project()` 获取文件统计和技术栈线索，再调用 `find_project_docs()` 补充文档、依赖和测试目录信息，随后由 `generate_project_summary()` 生成 Markdown，最后通过 `validate_report()` 校验必要章节并写入输出文件。

## 安全边界

- 默认跳过 `.git`、`.venv`、`node_modules`、`dist`、`build`、`__pycache__`、`.pytest_cache`。
- 不跟随解析后位于项目目录外的符号链接。
- MCP 工具只基于用户传入的项目目录读取信息，不提供任意文件读取工具。
- MCP 的报告工具返回 Markdown 字符串，不写入文件，避免远程调用造成越权写入。

## 演示脚本提纲

1. 展示 README 中的环境版本和安装命令。
2. 运行 `uv run pytest`，说明 11 条自动化测试覆盖点。
3. 运行 `uv run python main.py --project . --output project-summary.md`。
4. 打开 `project-summary.md`，说明项目名称、文件统计、文档、依赖、测试和技术栈推断。
5. 说明 MCP 三个工具、Loop 最大 5 步停止条件和 `SKILL.md` 的用途。
6. 演示视频文件位于 `docs/刘远帅-Demo-VibeCoding-演示视频.mp4`，时长约 4 分 56 秒。
