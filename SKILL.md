# 快速熟悉一个新项目

## 适用场景

当新成员接手一个本地代码仓库、需要在短时间内了解项目用途、入口、依赖、测试方式和主要技术栈时，使用本 Skill。它适合项目初看、交接前检查、AI 辅助阅读代码和生成项目概览报告。

## 执行步骤

1. 确认项目根目录，避免扫描错误目录。
2. 优先读取 README、依赖文件和测试目录。
3. 统计文件数量和主要文件类型，跳过生成物和依赖缓存目录。
4. 根据常见文件推断语言、框架、包管理器和测试工具。
5. 查找项目入口，例如 `main.py`、`app.py`、`package.json` scripts 或框架配置。
6. 运行安全的只读检查命令，例如目录列表、测试发现或版本检查。
7. 生成一份 Markdown 项目概览，并标明不确定信息。
8. 如果项目提供 MCP Server，实际调用项目分析工具，而不是只检查工具名称。
9. 对照实际文件复核报告，修正明显错误。

## 优先检查的文件

- `README.md`
- `pyproject.toml`
- `requirements.txt`
- `package.json`
- `setup.py`
- `tests/`
- `test/`
- `src/`
- `main.py`
- `.gitignore`

## 建议运行的命令

```bash
pwd
find . -maxdepth 2 -type f
git status --short --branch
uv run python --version
uv run pytest
uv run python main.py --project . --output project-summary.md
uv run python -c "import asyncio, mcp_server; print(asyncio.run(mcp_server.call_tool('scan_project', {'project_path': '.'}))[0].text[:500])"
uv run python -c "import asyncio, mcp_server; print(asyncio.run(mcp_server.call_tool('find_project_docs', {'project_path': '.'}))[0].text[:500])"
uv run python -c "import asyncio, mcp_server; print(asyncio.run(mcp_server.call_tool('generate_project_summary', {'project_path': '.'}))[0].text[:500])"
```

## 安全限制

- 不读取用户指定项目目录以外的文件。
- 不输出密钥、Token、账号凭据或私有配置内容。
- 不扫描 `.git`、`node_modules`、`dist`、`build`、`.venv` 等目录。
- 符号链接解析后如果指向项目目录外，必须跳过。
- MCP 工具只应接收项目目录参数，不应暴露任意文件读取参数。
- 不执行会修改业务数据、删除文件或上传内容的命令。

## 完成标准

- 能说明项目用途、入口、主要模块、数据流和启动方式。
- 能列出 README、依赖文件、测试目录和主要技术栈线索。
- 能生成 Markdown 概览报告。
- 能说明报告中哪些判断来自文件名推断，哪些仍需人工确认。
- 如果存在 MCP Server，能证明工具被实际调用并说明授权目录边界。
- 自动化测试通过，且报告不包含敏感信息。
