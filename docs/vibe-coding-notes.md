# vibe-coding-notes

## 编码前简短实施计划

1. 使用 Python 和 `uv` 初始化项目。
2. 先写 pytest 测试，覆盖扫描、排除目录、文档查找、报告生成、非法路径和符号链接安全。
3. 实现 `project_explorer/core.py` 中的核心能力。
4. 添加 CLI 入口和 MCP Server。
5. 补充 README、概念说明、`SKILL.md` 和项目笔记。
6. 对照任务验收标准复查报告语言、MCP 调用证据和安全边界。
7. 运行测试、查看 Git Diff、生成 `project-summary.md`，最后提交并推送。

## 有帮助的提示词

1. “认真读取任务文件，整理目标、交付物、验收标准和边界限制。”
2. “技术栈选择 Python，使用当前文件夹作为本地仓库，并创建 GitHub 公开远程仓库。”
3. “给出完整执行方案，补充安全边界、测试计划、MCP 和 Loop 的实现要求。”
4. “Implement the plan.”
5. “仔细查看验收标准，生成的有效报告要有简体中文注释。”
6. “不要只证明 MCP Tool 名称，要按 MCP 实践要求证明三个能力被封装和调用，并验证授权目录边界。”

## AI 结果存在问题并修正

问题一：环境检查发现系统默认 `python3` 是 3.9.6，而任务要求 Python 3.11+。如果直接使用系统 Python，README 中的环境验证会不合格，依赖安装和测试也可能不可复现。

修正：选择 `uv` 作为项目级环境管理工具，添加 `.python-version` 固定为 3.11，并通过 `uv run python --version` 验证实际运行版本为 Python 3.11.15。

问题二：初始 MCP Server 使用了 `mcp.server.fastmcp` 导入路径，但本项目通过 `uv` 安装的是 `mcp` 2.0.0，实际包结构中不存在该模块。

修正：检查已安装包的 `mcp.server` 模块和 `Server` 签名后，改用 `mcp.server.lowlevel.Server` 的 callback 注册方式，并补充 `tests/test_mcp_server.py`，验证三个工具可以列出且报告工具返回 Markdown。

问题三：初始生成的 `project-summary.md` 是英文标题和字段，虽然内容有效，但不利于按中文任务书做演示，也缺少“说明”形式的中文注释。

修正：将报告标题、章节和空值文案改为简体中文，并在每个章节加入 `> 说明：...` 注释；同时更新 `REQUIRED_REPORT_SECTIONS`，让 Loop 校验中文报告结构，并增加测试验证中文说明。

问题四：早期 MCP 验证只打印三个 Tool 名称，只能证明工具注册，不能充分证明三个能力已通过 MCP Tool 调用，也不能直接证明 MCP 层的授权边界。

修正：把 `init.sh` 改为 MCP tool invocation check，实际调用 `scan_project`、`find_project_docs` 和 `generate_project_summary`；在 `mcp_server.call_tool()` 中增加参数校验，只允许 `project_path`，拒绝额外参数、缺失路径和空路径；新增 MCP 层测试，验证三个 Tool 都能调用，并验证越界符号链接通过 MCP 调用时会被跳过。

## 修改后的检查

每个关键阶段后执行：

```bash
uv run pytest
uv run pytest tests/test_mcp_server.py -q
uv run python main.py --project . --output project-summary.md
./init.sh
git status --short
git diff
```

检查重点：

- 是否只新增任务相关文件。
- `.venv/`、缓存和个人凭据是否没有进入 Git。
- 测试是否覆盖任务要求的异常处理和边界限制。
- MCP 验证是否实际调用三个 Tool，而不是只打印 Tool 名称。
- 生成的报告是否包含简体中文章节和说明。

## 主要代码说明

`project_explorer/core.py` 是核心模块。`scan_project()` 负责安全遍历项目目录并统计文件；`find_project_docs()` 负责查找 README、依赖文件和测试目录；`generate_project_summary()` 把扫描结果组合成带简体中文说明的 Markdown；`run_analysis_loop()` 用最多 5 步完成扫描、补查、生成、校验和写入。

`main.py` 是 CLI 入口，只做参数解析和结果输出。`mcp_server.py` 使用 MCP v2 low-level Server 暴露三个工具，并在 Tool 调用入口限制参数只能是 `project_path`。这样 MCP Server 表达的是“分析一个用户授权项目目录”的能力，而不是任意文件读取能力。
