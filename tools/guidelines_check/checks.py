"""The self-checks. Each check takes the loaded repository and returns findings."""

import os
import re
from collections.abc import Callable
from pathlib import Path
from urllib.parse import unquote

from guidelines_check.model import Finding, Repo
from guidelines_check.parse import enforcer_map, expand_item, spec_items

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


def check_enforcer_map(repo: Repo) -> list[Finding]:
    """Report map entries that name no rule of the file and rules the map leaves out."""
    findings: list[Finding] = []
    for path, text in repo.files.items():
        rows = enforcer_map(path, text)
        if not rows:
            continue
        rules = [rule for rule in repo.rules if rule.path == path]
        known = [rule.id for rule in rules]
        covered: set[str] = set()
        for line, cell in rows:
            for item in spec_items(cell):
                try:
                    covered |= expand_item(item, known)
                except ValueError:
                    message = f"map entry '{item}' names no rule defined in this file"
                    findings.append(Finding("enforcer-map", path, line, message))
        for rule in rules:
            if not rule.withdrawn and rule.id not in covered:
                message = f"{rule.id} is in no row of the rule-to-enforcer map"
                findings.append(Finding("enforcer-map", path, rule.line, message))
    return findings


_FENCE = re.compile(r"^ {0,3}(```|~~~)")
_CODE_SPAN = re.compile(r"(`+).+?\1")
_INLINE_LINK = re.compile(
    r"""!?\[(?:[^\[\]]|\[[^\]]*\])*\]\(\s*(<[^>]*>|[^)\s]*)(?:\s+(?:"[^"]*"|'[^']*'))?\s*\)"""
)
_LINK_DEFINITION = re.compile(r"^ {0,3}\[[^\]]+\]:\s*(\S+)")
_HEADING = re.compile(r"^ {0,3}#{1,6}\s+(.*?)(?:\s+#+)?\s*$")
_HTML_ANCHOR = re.compile(r"""<a\s[^>]*?(?:id|name)=["']([^"']+)["']""")
_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.\-]*:")


def _prose_lines(text: str) -> list[tuple[int, str]]:
    """Return ``(line number, line)`` for the lines outside fenced code."""
    lines: list[tuple[int, str]] = []
    fence: str | None = None
    for number, line in enumerate(text.split("\n"), start=1):
        marker = _FENCE.match(line)
        if fence is not None:
            if marker is not None and marker.group(1) == fence:
                fence = None
        elif marker is not None:
            fence = marker.group(1)
        else:
            lines.append((number, line))
    return lines


def _slug(heading: str) -> str:
    """Return the GitHub anchor for a heading, before any duplicate suffix."""
    plain = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", heading)
    return re.sub(r"[^\w\- ]", "", plain.lower()).replace(" ", "-")


def _anchors(text: str) -> set[str]:
    anchors: set[str] = set()
    seen: dict[str, int] = {}
    for _, line in _prose_lines(text):
        anchors.update(_HTML_ANCHOR.findall(line))
        heading = _HEADING.match(line)
        if heading is None:
            continue
        slug = _slug(heading.group(1))
        count = seen.get(slug, 0)
        seen[slug] = count + 1
        anchors.add(slug if count == 0 else f"{slug}-{count}")
    return anchors


def _links_in(text: str) -> list[tuple[int, str]]:
    found: list[tuple[int, str]] = []
    for number, raw in _prose_lines(text):
        line = _CODE_SPAN.sub(lambda m: " " * len(m.group(0)), raw)
        targets = [m.group(1) for m in _INLINE_LINK.finditer(line)]
        definition = _LINK_DEFINITION.match(line)
        if definition is not None:
            targets.append(definition.group(1))
        found.extend((number, target.strip("<>")) for target in targets)
    return found


def check_links(repo: Repo) -> list[Finding]:
    """Report relative links to a missing file or to a heading anchor that does not exist."""
    findings: list[Finding] = []
    anchors: dict[Path, set[str]] = {}

    def anchors_of(path: Path) -> set[str]:
        if path not in anchors:
            text = repo.files.get(path)
            if text is None:
                text = path.read_text(encoding="utf-8-sig")
            anchors[path] = _anchors(text)
        return anchors[path]

    for path, text in repo.files.items():
        if path.suffix.lower() != ".md":
            continue
        for line, target in _links_in(text):
            if not target or _SCHEME.match(target):
                continue
            location, _, fragment = target.partition("#")
            location = unquote(location.partition("?")[0])
            fragment = unquote(fragment)
            if location.startswith("/"):
                resolved = repo.root / location.lstrip("/")
            elif location:
                resolved = Path(os.path.normpath(path.parent / location))
            else:
                resolved = path
            if not resolved.exists():
                message = f"link target '{target}' does not exist"
                findings.append(Finding("links", path, line, message))
            elif fragment and resolved.is_file() and resolved.suffix.lower() == ".md":
                if fragment.lower() not in anchors_of(resolved):
                    message = f"link '{target}' has no heading with anchor '#{fragment}'"
                    findings.append(Finding("links", path, line, message))
    return findings


CHECKS: dict[str, Check] = {
    "unique-ids": check_unique_ids,
    "versions": check_versions,
    "enforcer-map": check_enforcer_map,
    "links": check_links,
}

ENABLED: tuple[str, ...] = ("unique-ids", "versions", "enforcer-map", "links")
