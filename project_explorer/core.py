from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable


EXCLUDED_DIRS = {
    # 录制时重点说明：这些目录是依赖、缓存或构建产物，不应计入项目源码扫描。
    ".git",
    ".venv",
    "node_modules",
    "dist",
    "build",
    "__pycache__",
    ".pytest_cache",
}

README_NAMES = {"readme.md", "readme.txt", "readme.rst"}
DEPENDENCY_FILES = {
    "pyproject.toml",
    "requirements.txt",
    "setup.py",
    "setup.cfg",
    "package.json",
    "pnpm-lock.yaml",
    "package-lock.json",
}
TEST_DIR_NAMES = {"tests", "test", "__tests__"}

REQUIRED_REPORT_SECTIONS = [
    "# 项目概览报告",
    "## 项目信息",
    "## 文件类型统计",
    "## 文档线索",
    "## 依赖文件",
    "## 测试目录",
    "## 可能的技术栈",
    "## 警告信息",
]


class ProjectAccessError(ValueError):
    """Raised when a project path cannot be scanned safely."""


@dataclass(frozen=True)
class ProjectScanResult:
    project_name: str
    root_path: str
    file_count: int
    file_types: dict[str, int]
    likely_stack: list[str]
    warnings: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class ProjectDocsResult:
    readmes: list[str]
    dependency_files: list[str]
    test_directories: list[str]
    documents: list[str]
    warnings: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class LoopResult:
    status: str
    message: str
    steps_used: int
    output_path: str | None = None


def resolve_project_root(project_path: str | Path) -> Path:
    # 所有扫描都先统一解析根目录，非法路径会进入明确的失败分支。
    root = Path(project_path).expanduser()
    if not root.exists():
        raise ProjectAccessError(f"Project path does not exist: {root}")
    if not root.is_dir():
        raise ProjectAccessError(f"Project path is not a directory: {root}")
    return root.resolve()


def is_within_root(path: Path, root: Path) -> bool:
    # 安全边界：符号链接解析后必须仍在用户指定项目目录内。
    try:
        path.resolve().relative_to(root)
    except ValueError:
        return False
    return True


def iter_project_files(project_path: str | Path) -> tuple[list[Path], list[str]]:
    root = resolve_project_root(project_path)
    files: list[Path] = []
    warnings: list[str] = []

    def walk(directory: Path) -> None:
        try:
            entries = sorted(directory.iterdir(), key=lambda entry: entry.name.lower())
        except OSError as exc:
            warnings.append(f"Cannot read directory {directory.relative_to(root)}: {exc}")
            return

        for entry in entries:
            rel = entry.relative_to(root)
            if entry.is_dir() and entry.name in EXCLUDED_DIRS:
                continue
            if entry.is_symlink() and not is_within_root(entry, root):
                # 发现越界链接时只记录警告，不跟随读取，避免访问授权目录外文件。
                warnings.append(f"Skipped symlink outside project: {rel}")
                continue
            if entry.is_dir():
                walk(entry)
                continue
            if entry.is_file():
                files.append(entry)

    walk(root)
    return files, warnings


def scan_project(project_path: str | Path) -> ProjectScanResult:
    # 基础扫描功能：项目名、文件数量、文件类型统计和技术栈线索都从这里产生。
    root = resolve_project_root(project_path)
    files, warnings = iter_project_files(root)
    file_types = Counter(_file_extension(path) for path in files)
    docs = find_project_docs(root)
    stack = infer_likely_stack(files, docs)

    return ProjectScanResult(
        project_name=root.name,
        root_path=str(root),
        file_count=len(files),
        file_types=dict(sorted(file_types.items())),
        likely_stack=stack,
        warnings=[*warnings, *docs.warnings],
    )


def find_project_docs(project_path: str | Path) -> ProjectDocsResult:
    # 文档发现功能：对应任务书要求的 README、依赖文件和测试目录查找。
    root = resolve_project_root(project_path)
    files, warnings = iter_project_files(root)
    readmes: list[str] = []
    dependency_files: list[str] = []
    documents: list[str] = []
    test_directories: set[str] = set()

    for path in files:
        rel = path.relative_to(root).as_posix()
        name_lower = path.name.lower()
        if name_lower in README_NAMES:
            readmes.append(rel)
        if path.name in DEPENDENCY_FILES:
            dependency_files.append(rel)
        if path.suffix.lower() in {".md", ".rst", ".txt"}:
            documents.append(rel)

    for candidate in _safe_directories(root, warnings):
        if candidate.name in TEST_DIR_NAMES:
            test_directories.add(candidate.relative_to(root).as_posix())

    return ProjectDocsResult(
        readmes=sorted(readmes),
        dependency_files=sorted(dependency_files),
        test_directories=sorted(test_directories),
        documents=sorted(documents),
        warnings=warnings,
    )


def infer_likely_stack(files: Iterable[Path], docs: ProjectDocsResult) -> list[str]:
    # 技术栈推断只基于常见文件名和后缀，是线索判断，不替代人工确认。
    names = {path.name for path in files}
    suffixes = {path.suffix.lower() for path in files}
    stack: list[str] = []

    if {".py"} & suffixes or {"pyproject.toml", "requirements.txt", "setup.py"} & names:
        stack.append("Python")
    if "package.json" in names or {".js", ".jsx"} & suffixes:
        stack.append("Node.js / JavaScript")
    if {".ts", ".tsx"} & suffixes:
        stack.append("TypeScript")
    if "pytest.ini" in names or any(path.endswith(".py") for path in docs.test_directories) or "tests" in docs.test_directories:
        stack.append("pytest")
    if any(name.startswith("vite.config.") for name in names):
        stack.append("Vite")
    if any(name.startswith("next.config.") for name in names):
        stack.append("Next.js")
    if docs.readmes:
        stack.append("Documentation present")

    return stack or ["Unknown"]


def generate_project_summary(project_path: str | Path) -> str:
    # 把扫描结果整理成 Markdown，这也是 CLI 最终写入 project-summary.md 的内容。
    scan = scan_project(project_path)
    docs = find_project_docs(project_path)

    return "\n".join(
        [
            "# 项目概览报告",
            "",
            "## 项目信息",
            "> 说明：以下信息来自用户指定的项目目录，用于快速确认扫描对象。",
            f"- 项目名称：{scan.project_name}",
            f"- 项目根目录：{scan.root_path}",
            f"- 文件数量：{scan.file_count}",
            "",
            "## 文件类型统计",
            "> 说明：文件统计已跳过依赖、缓存和构建产物目录。",
            *_format_mapping(scan.file_types),
            "",
            "## 文档线索",
            "> 说明：优先展示 README；如果没有 README，则展示可识别的 Markdown、RST 或 TXT 文档。",
            *_format_list(docs.readmes or docs.documents),
            "",
            "## 依赖文件",
            "> 说明：依赖文件用于判断安装方式和项目技术栈。",
            *_format_list(docs.dependency_files),
            "",
            "## 测试目录",
            "> 说明：测试目录用于判断项目是否具备自动化验证入口。",
            *_format_list(docs.test_directories),
            "",
            "## 可能的技术栈",
            "> 说明：技术栈判断基于文件名、依赖文件和测试目录推断，仍需人工确认。",
            *_format_list(scan.likely_stack),
            "",
            "## 警告信息",
            "> 说明：这里记录无法读取目录或跳过越界符号链接等安全边界情况。",
            *_format_list(scan.warnings or docs.warnings),
            "",
        ]
    )


def validate_report(report: str) -> list[str]:
    # 报告校验保证输出包含验收需要的固定章节。
    return [section for section in REQUIRED_REPORT_SECTIONS if section not in report]


def run_analysis_loop(project_path: str | Path, output_path: str | Path, max_steps: int = 5) -> LoopResult:
    # Agent Loop 实践：每推进一个阶段就增加步数，最多 5 步，避免无限循环。
    steps = 0
    try:
        steps += 1
        scan = scan_project(project_path)
        if scan.file_count == 0:
            # 明确失败条件：项目目录存在，但没有可读文件。
            return LoopResult("failed", "No readable files found in project.", steps)

        steps += 1
        docs = find_project_docs(project_path)

        steps += 1
        if not docs.readmes or not docs.dependency_files or not docs.test_directories:
            # 信息不完整时补查一次，模拟“观察结果后继续执行”的 Loop 过程。
            docs = find_project_docs(project_path)

        steps += 1
        report = generate_project_summary(project_path)

        steps += 1
        missing = validate_report(report)
        if missing:
            # 报告缺少必要章节时失败，避免输出看似成功但内容不完整的文件。
            return LoopResult("failed", f"Report missing required sections: {', '.join(missing)}", steps)
        if steps > max_steps:
            return LoopResult("timeout", f"Analysis exceeded {max_steps} steps.", steps)

        output = Path(output_path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(report, encoding="utf-8")
        # 明确完成条件：报告已生成并通过章节校验。
        return LoopResult("completed", "Project summary generated.", steps, str(output))
    except (OSError, ProjectAccessError) as exc:
        return LoopResult("failed", str(exc), max(steps, 1))


def _file_extension(path: Path) -> str:
    return path.suffix.lower() or "[no extension]"


def _safe_directories(root: Path, warnings: list[str]) -> list[Path]:
    directories: list[Path] = []

    def walk(directory: Path) -> None:
        try:
            entries = sorted(directory.iterdir(), key=lambda entry: entry.name.lower())
        except OSError as exc:
            warnings.append(f"Cannot read directory {directory.relative_to(root)}: {exc}")
            return

        for entry in entries:
            if entry.is_dir() and entry.name in EXCLUDED_DIRS:
                continue
            if entry.is_symlink() and not is_within_root(entry, root):
                warnings.append(f"Skipped symlink outside project: {entry.relative_to(root)}")
                continue
            if entry.is_dir():
                directories.append(entry)
                walk(entry)

    walk(root)
    return directories


def _format_list(items: Iterable[str]) -> list[str]:
    values = list(items)
    if not values:
        return ["- 未发现"]
    return [f"- {item}" for item in values]


def _format_mapping(items: dict[str, int]) -> list[str]:
    if not items:
        return ["- 未发现"]
    return [f"- {key}: {value}" for key, value in items.items()]
