from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable


EXCLUDED_DIRS = {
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
    "# Project Summary",
    "## Project",
    "## File Statistics",
    "## Documentation",
    "## Dependencies",
    "## Tests",
    "## Likely Stack",
    "## Warnings",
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
    root = Path(project_path).expanduser()
    if not root.exists():
        raise ProjectAccessError(f"Project path does not exist: {root}")
    if not root.is_dir():
        raise ProjectAccessError(f"Project path is not a directory: {root}")
    return root.resolve()


def is_within_root(path: Path, root: Path) -> bool:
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
    scan = scan_project(project_path)
    docs = find_project_docs(project_path)

    return "\n".join(
        [
            "# Project Summary",
            "",
            "## Project",
            f"- Name: {scan.project_name}",
            f"- Root: {scan.root_path}",
            f"- File count: {scan.file_count}",
            "",
            "## File Statistics",
            *_format_mapping(scan.file_types),
            "",
            "## Documentation",
            *_format_list(docs.readmes or docs.documents),
            "",
            "## Dependencies",
            *_format_list(docs.dependency_files),
            "",
            "## Tests",
            *_format_list(docs.test_directories),
            "",
            "## Likely Stack",
            *_format_list(scan.likely_stack),
            "",
            "## Warnings",
            *_format_list(scan.warnings or docs.warnings),
            "",
        ]
    )


def validate_report(report: str) -> list[str]:
    return [section for section in REQUIRED_REPORT_SECTIONS if section not in report]


def run_analysis_loop(project_path: str | Path, output_path: str | Path, max_steps: int = 5) -> LoopResult:
    steps = 0
    try:
        steps += 1
        scan = scan_project(project_path)
        if scan.file_count == 0:
            return LoopResult("failed", "No readable files found in project.", steps)

        steps += 1
        docs = find_project_docs(project_path)

        steps += 1
        if not docs.readmes or not docs.dependency_files or not docs.test_directories:
            docs = find_project_docs(project_path)

        steps += 1
        report = generate_project_summary(project_path)

        steps += 1
        missing = validate_report(report)
        if missing:
            return LoopResult("failed", f"Report missing required sections: {', '.join(missing)}", steps)
        if steps > max_steps:
            return LoopResult("timeout", f"Analysis exceeded {max_steps} steps.", steps)

        output = Path(output_path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(report, encoding="utf-8")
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
        return ["- None found"]
    return [f"- {item}" for item in values]


def _format_mapping(items: dict[str, int]) -> list[str]:
    if not items:
        return ["- None found"]
    return [f"- {key}: {value}" for key, value in items.items()]
