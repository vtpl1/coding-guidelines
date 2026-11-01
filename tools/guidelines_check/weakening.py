"""Detect rule changes that weaken a gate, and report them."""

import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from guidelines_check.model import Finding, Repo, Rule
from guidelines_check.parse import RULE_PREFIXES

Kind = Literal["deleted", "withdrawn", "enforcer-weakened", "obligation-weakened", "number-changed"]

_ENFORCER_MARKS = ("[lint]", "[ci]", "[test]")
_MUST = re.compile(r"\bmust\b", re.IGNORECASE)
_LINK_TARGET = re.compile(r"\]\([^)]*\)")
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
# A version is a v-prefixed number, a number of three or more parts, or a two-part number
# directly after a capitalised word and a space ("Go 1.27"). Any other decimal is a threshold.
_VERSION = re.compile(
    r"\bv\d+(?:\.\d+)+"
    r"|\b\d+\.\d+\.\d+(?:\.\d+)*"
    r"|\b[A-Z][A-Za-z]* \d+\.\d+(?!\.?\d)"
)
_RULE_REF = re.compile(
    rf"\b(?:{'|'.join(sorted(RULE_PREFIXES))})-(?:[A-Z]+-)*\d+\b"
    r"|\bP-\d+\b|\bR-(?:[DT]?\d+[a-z]?)\b"
)
_NUMBER = re.compile(r"\d+(?:\.\d+)?")
_CHANGELOG_SECTION = re.compile(r"^## ", re.MULTILINE)
_CHANGELOG_HEADING = re.compile(r"^## .*$", re.MULTILINE)
_CELL_WIDTH = 80
_NEEDS_MAJOR: frozenset[Kind] = frozenset(
    {"deleted", "withdrawn", "enforcer-weakened", "obligation-weakened"}
)


@dataclass(frozen=True, slots=True)
class Change:
    """One way a rule that exists in the base was weakened in the head."""

    kind: Kind
    rule_id: str
    before: str
    after: str


def _numbers(text: str) -> Counter[str]:
    """Return the multiset of numbers in ``text``, ignoring links, dates, IDs and versions."""
    for pattern in (_LINK_TARGET, _DATE, _RULE_REF, _VERSION):
        text = pattern.sub(" ", text)
    return Counter(_NUMBER.findall(text))


def _marks(enforcer: str) -> set[str]:
    return {mark for mark in _ENFORCER_MARKS if mark in enforcer}


def _changes_of(before: Rule, after: Rule | None) -> list[Change]:
    if after is None:
        return [Change("deleted", before.id, before.text, "")]
    if before.withdrawn:
        return []
    if after.withdrawn:
        return [Change("withdrawn", before.id, before.text, after.text)]
    changes: list[Change] = []
    if _marks(before.enforcer) - _marks(after.enforcer):
        changes.append(Change("enforcer-weakened", before.id, before.enforcer, after.enforcer))
    must_before, must_after = len(_MUST.findall(before.text)), len(_MUST.findall(after.text))
    if must_after < must_before:
        counts = (f"{must_before} x must", f"{must_after} x must")
        changes.append(Change("obligation-weakened", before.id, *counts))
    numbers_before, numbers_after = _numbers(before.text), _numbers(after.text)
    if numbers_before != numbers_after:
        changes.append(
            Change(
                "number-changed",
                before.id,
                ", ".join(sorted(numbers_before.elements())),
                ", ".join(sorted(numbers_after.elements())),
            )
        )
    return changes


def find_changes(base: Repo, head: Repo) -> list[Change]:
    """Return the weakening changes of each rule in ``base``, in base order."""
    in_head: dict[str, Rule] = {}
    for rule in head.rules:
        in_head.setdefault(rule.id, rule)
    seen: set[str] = set()
    changes: list[Change] = []
    for rule in base.rules:
        if rule.id not in seen:
            seen.add(rule.id)
            changes.extend(_changes_of(rule, in_head.get(rule.id)))
    return changes


def _newest_section(changelog: str) -> tuple[str, int]:
    """Return the first ``## `` section of ``changelog`` and its line number."""
    sections = list(_CHANGELOG_SECTION.finditer(changelog))
    if not sections:
        return "", 1
    start = sections[0].start()
    end = sections[1].start() if len(sections) > 1 else len(changelog)
    return changelog[start:end], changelog.count("\n", 0, start) + 1


def _is_new_section(section: str, base_changelog: str) -> bool:
    """Return whether the heading line of ``section`` is not a heading of ``base_changelog``."""
    heading = section.split("\n", 1)[0].strip()
    return heading not in {line.strip() for line in _CHANGELOG_HEADING.findall(base_changelog)}


def _major(version: str) -> int | None:
    head = version.split(".", 1)[0]
    return int(head) if head.isdigit() else None


def _mentions(section: str, rule_id: str) -> bool:
    return re.search(rf"(?<![\w-]){re.escape(rule_id)}(?![\w-])", section) is not None


def check_release(
    changes: list[Change],
    base_version: str,
    head_version: str,
    changelog: str,
    base_changelog: str,
) -> list[Finding]:
    """Report weakening changes the release does not own up to.

    Every change needs its rule ID named in the newest (first) ``## `` section of
    ``changelog``, and that section must be new: its heading line is not a heading of
    ``base_changelog``. A change of any kind but ``number-changed`` also needs the head
    MAJOR version to be greater than the base MAJOR version.
    """
    section, line = _newest_section(changelog)
    if not _is_new_section(section, base_changelog):
        section = ""
    base_major, head_major = _major(base_version), _major(head_version)
    major_raised = base_major is not None and head_major is not None and head_major > base_major
    findings: list[Finding] = []
    for change in changes:
        needs = []
        if change.kind in _NEEDS_MAJOR and not major_raised:
            needs.append(f"a MAJOR version above {base_version} (README has {head_version})")
        if not _mentions(section, change.rule_id):
            needs.append("its rule ID in a new top CHANGELOG section")
        if needs:
            message = f"{change.rule_id} ({change.kind}) needs {' and '.join(needs)}"
            findings.append(Finding("release", Path("CHANGELOG.md"), line, message))
    return findings


def _cell(value: str) -> str:
    shortened = value if len(value) <= _CELL_WIDTH else value[: _CELL_WIDTH - 3] + "..."
    return shortened.replace("|", "\\|").replace("\n", " ")


def render_report(changes: list[Change], base_ref: str) -> str:
    """Return the Markdown gate-weakening report for ``changes`` since ``base_ref``."""
    lines = ["# Gate-weakening report", ""]
    if not changes:
        lines.append(f"No gate-weakening changes since {base_ref}.")
    else:
        lines += [f"Changes since {base_ref}.", "", "| Rule | Change | Before | After |"]
        lines.append("|---|---|---|---|")
        lines += [
            f"| {change.rule_id} | {change.kind} | {_cell(change.before)} | {_cell(change.after)} |"
            for change in changes
        ]
    return "\n".join(lines) + "\n"
