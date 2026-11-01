"""Command line for ``python -m guidelines_check``."""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from guidelines_check.checks import CHECKS, ENABLED
from guidelines_check.gate import main as run_gate
from guidelines_check.gitref import GitError, default_base, load_repo_at
from guidelines_check.model import Finding, Repo
from guidelines_check.parse import VERSION_LINE, load_repo
from guidelines_check.weakening import check_release, find_changes, render_report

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
    commands = parser.add_subparsers(dest="command")
    report = commands.add_parser("report", help="report gate-weakening changes since a base ref")
    report.add_argument("--base", metavar="REF", help="base ref (default: the newest tag)")
    report.add_argument(
        "--summary", type=Path, metavar="PATH", help="also append the report to this file"
    )
    gate = commands.add_parser(
        "gate", help="run the pre-commit gate: lint, types, tests, checks, report"
    )
    gate.add_argument(
        "--allow-dirty",
        action="store_true",
        help="check the working tree even when files the checks read differ from the index",
    )
    return parser


def _only_in(findings: list[Finding], files: list[Path]) -> list[Finding]:
    wanted = {path.resolve() for path in files}
    return [finding for finding in findings if finding.path.resolve() in wanted]


def _readme_version(repo: Repo) -> str | None:
    text = repo.files.get(repo.root / "README.md", "")
    match = VERSION_LINE.search(text)
    return match.group(1) if match else None


def _run_report(root: Path, base: str | None, summary: Path | None) -> int:
    """Print the gate-weakening report; return 0, 1 (unreleased weakening) or 2 (no base)."""
    try:
        base_ref = base if base is not None else default_base(root)
        base_repo = load_repo_at(root, base_ref)
    except GitError as failure:
        sys.stderr.write(f"{failure}\n")
        return 2
    head_repo = load_repo(root)
    base_version, head_version = _readme_version(base_repo), _readme_version(head_repo)
    if base_version is None or head_version is None:
        where = base_ref if base_version is None else "the working tree"
        sys.stderr.write(f"README.md at {where} has no '**Version:** X.Y.Z' line\n")
        return 2
    changes = find_changes(base_repo, head_repo)
    text = render_report(changes, base_ref)
    changelog = head_repo.files.get(root / "CHANGELOG.md", "")
    base_changelog = base_repo.files.get(root / "CHANGELOG.md", "")
    findings = check_release(changes, base_version, head_version, changelog, base_changelog)
    rendered = [finding.render(root) for finding in findings]
    if rendered:
        text += "\n## Release check\n\n" + "".join(f"- {line}\n" for line in rendered)
    sys.stdout.write(text)
    if summary is not None:
        with summary.open("a", encoding="utf-8") as handle:
            handle.write(text)
    return 1 if findings else 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run the checks; return 0 (no findings), 1 (findings) or 2 (usage error)."""
    try:
        args = _build_parser().parse_args(argv)
    except SystemExit as exit_request:
        return exit_request.code if isinstance(exit_request.code, int) else 2

    names: list[str] = args.check or list(ENABLED)
    unknown = [name for name in names if name not in CHECKS]
    if unknown:
        sys.stderr.write(f"unknown check: {', '.join(unknown)} (available: {', '.join(CHECKS)})\n")
        return 2

    root = args.root.resolve()
    if not (root / "guidelines").is_dir():
        sys.stderr.write(f"not a guidelines repository (no guidelines/ directory): {root}\n")
        return 2
    if args.command == "gate":
        return run_gate(root, allow_dirty=args.allow_dirty)
    if args.command == "report":
        return _run_report(root, args.base, args.summary)
    repo = load_repo(root)
    findings: list[Finding] = []
    for name in names:
        findings.extend(CHECKS[name](repo))
    if args.file:
        findings = _only_in(findings, args.file)
    for finding in findings:
        sys.stdout.write(f"{finding.render(repo.root)}\n")
    return 1 if findings else 0
