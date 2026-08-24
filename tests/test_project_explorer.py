from pathlib import Path

import pytest

from project_explorer.core import (
    REQUIRED_REPORT_SECTIONS,
    ProjectAccessError,
    find_project_docs,
    generate_project_summary,
    run_analysis_loop,
    scan_project,
    validate_report,
)


def write_file(path: Path, content: str = "content") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def test_scan_project_counts_files_and_excludes_generated_directories(tmp_path: Path) -> None:
    write_file(tmp_path / "README.md", "# Demo")
    write_file(tmp_path / "src" / "main.py", "print('hello')")
    write_file(tmp_path / ".git" / "config", "secret")
    write_file(tmp_path / "node_modules" / "pkg" / "index.js", "module.exports = {}")
    write_file(tmp_path / "dist" / "bundle.js", "bundle")
    write_file(tmp_path / "build" / "app.bin", "binary")

    result = scan_project(tmp_path)

    assert result.project_name == tmp_path.name
    assert result.file_count == 2
    assert result.file_types[".md"] == 1
    assert result.file_types[".py"] == 1


def test_find_project_docs_identifies_readme_dependency_files_and_tests(tmp_path: Path) -> None:
    write_file(tmp_path / "README.md", "# Demo")
    write_file(tmp_path / "pyproject.toml", "[project]\nname='demo'")
    write_file(tmp_path / "tests" / "test_demo.py", "def test_demo(): pass")

    result = find_project_docs(tmp_path)

    assert result.readmes == ["README.md"]
    assert result.dependency_files == ["pyproject.toml"]
    assert result.test_directories == ["tests"]


def test_scan_project_infers_python_and_pytest_stack(tmp_path: Path) -> None:
    write_file(tmp_path / "pyproject.toml", "[project]\nname='demo'")
    write_file(tmp_path / "src" / "app.py", "print('demo')")
    write_file(tmp_path / "tests" / "test_app.py", "def test_app(): pass")

    result = scan_project(tmp_path)

    assert "Python" in result.likely_stack
    assert "pytest" in result.likely_stack


def test_generate_project_summary_contains_required_markdown_sections(tmp_path: Path) -> None:
    write_file(tmp_path / "README.md", "# Demo")
    write_file(tmp_path / "pyproject.toml", "[project]\nname='demo'")
    write_file(tmp_path / "src" / "app.py", "print('demo')")

    report = generate_project_summary(tmp_path)

    missing = validate_report(report)
    assert missing == []
    for section in REQUIRED_REPORT_SECTIONS:
        assert section in report


def test_scan_project_rejects_missing_project_path(tmp_path: Path) -> None:
    with pytest.raises(ProjectAccessError, match="does not exist"):
        scan_project(tmp_path / "missing")


def test_scan_project_skips_symlink_that_points_outside_project(tmp_path: Path) -> None:
    outside = tmp_path.parent / "outside-secret.txt"
    outside.write_text("secret", encoding="utf-8")
    write_file(tmp_path / "README.md", "# Demo")
    (tmp_path / "outside-link.txt").symlink_to(outside)

    result = scan_project(tmp_path)

    assert result.file_count == 1
    assert any("outside project" in warning for warning in result.warnings)


def test_run_analysis_loop_writes_report_and_finishes_within_five_steps(tmp_path: Path) -> None:
    write_file(tmp_path / "README.md", "# Demo")
    write_file(tmp_path / "pyproject.toml", "[project]\nname='demo'")
    output = tmp_path / "summary.md"

    result = run_analysis_loop(tmp_path, output)

    assert result.status == "completed"
    assert result.steps_used <= 5
    assert output.exists()
    assert validate_report(output.read_text(encoding="utf-8")) == []


def test_run_analysis_loop_fails_for_empty_project(tmp_path: Path) -> None:
    output = tmp_path / "summary.md"

    result = run_analysis_loop(tmp_path, output)

    assert result.status == "failed"
    assert "No readable files" in result.message
    assert not output.exists()
