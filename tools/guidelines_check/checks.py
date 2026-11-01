"""The self-checks. Each check takes the loaded repository and returns findings."""

import contextlib
import os
import re
from collections.abc import Callable
from pathlib import Path
from urllib.parse import unquote

from guidelines_check.model import Finding, Repo
from guidelines_check.parse import (
    _SEPARATOR_ROW,
    RUBRIC_ID,
    VERSION_LINE,
    enforcer_map,
    expand_item,
    prose_lines,
    read_text,
    rubric_ids,
    spec_items,
    split_row,
)

Check = Callable[[Repo], list[Finding]]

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
    match = VERSION_LINE.search(text)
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


_CODE_SPAN = re.compile(r"(`+).+?\1")
_INLINE_LINK = re.compile(
    r"""!?\[(?:[^\[\]]|\[[^\]]*\])*\]\(\s*(<[^>]*>|[^)\s]*)(?:\s+(?:"[^"]*"|'[^']*'))?\s*\)"""
)
_LINK_DEFINITION = re.compile(r"^ {0,3}\[[^\]]+\]:\s*(\S+)")
_HEADING = re.compile(r"^ {0,3}#{1,6}\s+(.*?)(?:\s+#+)?\s*$")
_HTML_ANCHOR = re.compile(r"""<a\s[^>]*?(?:id|name)=["']([^"']+)["']""")
_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.\-]*:")


def _slug(heading: str) -> str:
    """Return the GitHub anchor for a heading, before any duplicate suffix."""
    plain = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", heading)
    return re.sub(r"[^\w\- ]", "", plain.lower()).replace(" ", "-")


def _anchors(text: str) -> set[str]:
    anchors: set[str] = set()
    seen: dict[str, int] = {}
    for _, line in prose_lines(text):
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
    for number, raw in prose_lines(text):
        line = _CODE_SPAN.sub(lambda m: " " * len(m.group(0)), raw)
        targets = [m.group(1) for m in _INLINE_LINK.finditer(line)]
        definition = _LINK_DEFINITION.match(line)
        if definition is not None:
            targets.append(definition.group(1))
        found.extend((number, target.strip("<>")) for target in targets)
    return found


def _exists_exactly(path: Path, root: Path) -> bool:
    """Return whether ``path`` exists with the exact case of every component below ``root``.

    ``Path.exists`` ignores case on Windows and macOS, but GitHub does not.
    """
    if not path.exists():
        return False
    for current in (path, *path.parents):
        if current in (root, current.parent):
            break
        if current.name not in {entry.name for entry in current.parent.iterdir()}:
            return False
    return True


def check_links(repo: Repo) -> list[Finding]:
    """Report relative links to a missing file or to a heading anchor that does not exist."""
    findings: list[Finding] = []
    anchors: dict[Path, set[str]] = {}

    def anchors_of(path: Path) -> set[str]:
        if path not in anchors:
            text = repo.files.get(path)
            if text is None:
                text = read_text(path)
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
            if not _exists_exactly(resolved, repo.root):
                message = f"link target '{target}' does not exist"
                findings.append(Finding("links", path, line, message))
            elif fragment and resolved.is_file() and resolved.suffix.lower() == ".md":
                if fragment.lower() not in anchors_of(resolved):
                    message = f"link '{target}' has no heading with anchor '#{fragment}'"
                    findings.append(Finding("links", path, line, message))
    return findings


_RULES_ENFORCED_HEADER = "rules enforced"
_RUBRIC_ID_TOKEN = re.compile(rf"(?<![\w-]){RUBRIC_ID}(?![\w-])")
_OBLIGATION_WORDS = re.compile(
    r"\b(shall|required to|ought|need to|needs to|have to|has to|mandatory|recommended)\b",
    re.IGNORECASE,
)
_SHOULD = re.compile(r"\bshould\b", re.IGNORECASE)
_EXCEPTION = re.compile(r"\b(unless|except)\b", re.IGNORECASE)
_COMMON = ("guidelines", "common-coding-guidelines.md")


def _readme_cited(repo: Repo, known: list[str]) -> set[str]:
    """Return the rule IDs in the "Rules enforced" column of configs/README.md."""
    text = repo.files.get(repo.root / "configs" / "README.md", "")
    cited: set[str] = set()
    column: int | None = None
    previous = ""
    for _, line in prose_lines(text):
        if not line.lstrip().startswith("|"):
            column = None
        elif _SEPARATOR_ROW.match(line.strip()) and previous.lstrip().startswith("|"):
            header = [cell.lower() for cell in split_row(previous)]
            has_column = _RULES_ENFORCED_HEADER in header
            column = header.index(_RULES_ENFORCED_HEADER) if has_column else None
        elif column is not None:
            cells = split_row(line)
            for item in spec_items(cells[column] if column < len(cells) else ""):
                with contextlib.suppress(ValueError):
                    cited |= expand_item(item, known)
        previous = line
    return cited


def check_lint_cited(repo: Repo) -> list[Finding]:
    """Report [lint] rules that no baseline config or configs/README.md row cites.

    The README cites a rule only through its "Rules enforced" column; any other file
    under ``configs/`` cites a rule by mentioning its ID.
    """
    known = [rule.id for rule in repo.rules]
    cited = _readme_cited(repo, known)
    configs_dir = repo.root / "configs"
    readme_path = configs_dir / "README.md"
    config_text = "\n".join(
        text
        for path, text in repo.files.items()
        if configs_dir in path.parents and path != readme_path
    )
    findings: list[Finding] = []
    for rule in repo.rules:
        if rule.withdrawn or "[lint]" not in rule.enforcer:
            continue
        if "per language file" in rule.enforcer.lower() or rule.id in cited:
            continue
        if re.search(rf"(?<![\w-]){re.escape(rule.id)}(?![\w-])", config_text):
            continue
        message = f"{rule.id} is [lint] but no file under configs/ cites it"
        findings.append(Finding("lint-cited", rule.path, rule.line, message))
    return findings


def check_review_rubric(repo: Repo) -> list[Finding]:
    """Report [review] rules that name no rubric question or name one that does not exist."""
    common_path = repo.root.joinpath(*_COMMON)
    known = rubric_ids(repo.files.get(common_path, ""))
    findings: list[Finding] = []
    if not known:
        message = "no rubric questions found under the 'Review rubric' heading"
        findings.append(Finding("review-rubric", common_path, 1, message))
    for rule in repo.rules:
        if rule.withdrawn or "[review]" not in rule.enforcer:
            continue
        named = _RUBRIC_ID_TOKEN.findall(rule.enforcer)
        if not named:
            message = f"{rule.id} is [review] but names no rubric question (R-n)"
            findings.append(Finding("review-rubric", rule.path, rule.line, message))
        for question in dict.fromkeys(named):
            if known and question not in known:
                message = f"{rule.id} names {question}, which is not in the review rubric"
                findings.append(Finding("review-rubric", rule.path, rule.line, message))
    return findings


def check_obligation_words(repo: Repo) -> list[Finding]:
    """Report rule text that uses an obligation word other than the RFC 2119 words."""
    findings: list[Finding] = []
    for rule in repo.rules:
        if rule.withdrawn:
            continue
        text = _CODE_SPAN.sub(" ", rule.text)
        for word in dict.fromkeys(m.group(1).lower() for m in _OBLIGATION_WORDS.finditer(text)):
            message = f"{rule.id} uses '{word}'; use must, must not, should, should not or may"
            findings.append(Finding("obligation-words", rule.path, rule.line, message))
    return findings


def check_should_conditions(repo: Repo) -> list[Finding]:
    """Report "should" rules that state no exception with "unless" or "except"."""
    findings: list[Finding] = []
    for rule in repo.rules:
        if rule.withdrawn:
            continue
        text = _CODE_SPAN.sub(" ", rule.text)
        if _SHOULD.search(text) and not _EXCEPTION.search(text):
            message = f"{rule.id} says 'should' but states no exception with 'unless' or 'except'"
            findings.append(Finding("should-conditions", rule.path, rule.line, message))
    return findings


CHECKS: dict[str, Check] = {
    "unique-ids": check_unique_ids,
    "versions": check_versions,
    "enforcer-map": check_enforcer_map,
    "links": check_links,
    "lint-cited": check_lint_cited,
    "review-rubric": check_review_rubric,
    "obligation-words": check_obligation_words,
    "should-conditions": check_should_conditions,
}

ENABLED: tuple[str, ...] = ("unique-ids", "versions", "enforcer-map", "links")

PENDING: tuple[str, ...] = ("lint-cited", "review-rubric", "obligation-words", "should-conditions")
