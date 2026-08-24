from __future__ import annotations

import argparse
import sys
from pathlib import Path

from project_explorer.core import run_analysis_loop


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate a Markdown overview for a local project.")
    parser.add_argument("--project", required=True, help="Project directory to scan.")
    parser.add_argument("--output", default="project-summary.md", help="Markdown report output path.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    result = run_analysis_loop(Path(args.project), Path(args.output))
    print(result.message)
    if result.output_path:
        print(f"Report: {result.output_path}")
    return 0 if result.status == "completed" else 1


if __name__ == "__main__":
    sys.exit(main())
