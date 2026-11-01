"""The self-checks. Each check takes the loaded repository and returns findings."""

import re
from collections.abc import Callable
from pathlib import Path

from guidelines_check.model import Finding, Repo

Check = Callable[[Repo], list[Finding]]

_VERSION_LINE = re.compile(r"^\*\*Version:\*\*\s+(\d+\.\d+\.\d+)", re.MULTILINE)
_CHANGELOG_HEADING = re.compile(r"^## (\d+\.\d+\.\d+)\b", re.MULTILINE)


def _line_of(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def check_unique_ids(repo: Repo) -> list[Finding]:
    """Report every rule ID that is defined a second time."""
    first_seen: dict[str, tuple[Path, int]] = {}
    findings: list[Finding] = []
    for rule in repo.rules:
        if rule.id not in first_seen:
            first_seen[rule.id] = (rule.path, rule.line)
            continue
        first_path, first_line = first_seen[rule.id]
        where = f"{first_path.relative_to(repo.root).as_posix()}:{first_line}"
        findings.append(
            Finding("unique-ids", rule.path, rule.line, f"{rule.id} is already defined at {where}")
        )
    return findings


def _version_of(text: str) -> tuple[str, int] | None:
    match = _VERSION_LINE.search(text)
    if match is None:
        return None
    return match.group(1), _line_of(text, match.start())


def check_versions(repo: Repo) -> list[Finding]:
    """Report guideline versions that differ from the README and a missing changelog entry."""
    readme_path = repo.root / "README.md"
    if readme_path not in repo.files:
        return [Finding("versions", readme_path, 1, "README.md is missing")]
    readme = _version_of(repo.files[readme_path])
    if readme is None:
        return [Finding("versions", readme_path, 1, "README.md has no '**Version:** X.Y.Z' line")]
    expected = readme[0]
    findings: list[Finding] = []
    guidelines_dir = repo.root / "guidelines"
    for path, text in repo.files.items():
        if guidelines_dir not in path.parents or path.suffix != ".md":
            continue
        found = _version_of(text)
        if found is None:
            findings.append(Finding("versions", path, 1, "no '**Version:** X.Y.Z' line"))
        elif found[0] != expected:
            findings.append(
                Finding(
                    "versions",
                    path,
                    found[1],
                    f"version {found[0]} differs from README version {expected}",
                )
            )
    changelog_path = repo.root / "CHANGELOG.md"
    changelog = repo.files.get(changelog_path, "")
    if expected not in _CHANGELOG_HEADING.findall(changelog):
        message = f"no '## {expected}' entry for the README version"
        findings.append(Finding("versions", changelog_path, 1, message))
    return findings


CHECKS: dict[str, Check] = {
    "unique-ids": check_unique_ids,
    "versions": check_versions,
}

ENABLED: tuple[str, ...] = ("unique-ids", "versions")
