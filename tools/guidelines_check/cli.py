"""Command line for ``python -m guidelines_check``."""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from guidelines_check.checks import CHECKS, ENABLED
from guidelines_check.model import Finding
from guidelines_check.parse import load_repo

DEFAULT_ROOT = Path(__file__).resolve().parents[2]


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="guidelines_check",
        description="Self-check the coding guidelines repository.",
    )
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT, help="repository root")
    parser.add_argument(
        "--check",
        nargs="+",
        action="extend",
        default=[],
        metavar="NAME",
        help=f"checks to run (default: {' '.join(ENABLED)})",
    )
    parser.add_argument(
        "--file",
        nargs="+",
        action="extend",
        default=[],
        type=Path,
        metavar="PATH",
        help="keep only findings in these files",
    )
    return parser


def _only_in(findings: list[Finding], files: list[Path]) -> list[Finding]:
    wanted = {path.resolve() for path in files}
    return [finding for finding in findings if finding.path.resolve() in wanted]


def main(argv: Sequence[str] | None = None) -> int:
    """Run the checks; return 0 (no findings), 1 (findings) or 2 (usage error)."""
    try:
        args = _build_parser().parse_args(argv)
    except SystemExit as exit_request:
        return exit_request.code if isinstance(exit_request.code, int) else 2

    names: list[str] = args.check or list(ENABLED)
    unknown = [name for name in names if name not in CHECKS]
    if unknown:
        print(
            f"unknown check: {', '.join(unknown)} (available: {', '.join(CHECKS)})",
            file=sys.stderr,
        )
        return 2

    root = args.root.resolve()
    if not (root / "guidelines").is_dir():
        print(f"not a guidelines repository (no guidelines/ directory): {root}", file=sys.stderr)
        return 2
    repo = load_repo(root)
    findings: list[Finding] = []
    for name in names:
        findings.extend(CHECKS[name](repo))
    if args.file:
        findings = _only_in(findings, args.file)
    for finding in findings:
        print(finding.render(repo.root))
    return 1 if findings else 0
