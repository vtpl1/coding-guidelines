"""Read the guidelines repository and parse its Markdown rule tables."""

import re
from collections.abc import Sequence
from pathlib import Path

from guidelines_check.model import Repo, Rule

RULE_PREFIXES: frozenset[str] = frozenset(
    {"GEN", "GO", "CPP", "TS", "PY", "SH", "PB", "SEC", "OBS", "DATA", "RS"}
)

VERSION_LINE = re.compile(r"^\*\*Version:\*\*\s+(\d+\.\d+\.\d+)", re.MULTILINE)
_RULE_ID = re.compile(rf"^({'|'.join(sorted(RULE_PREFIXES))})-([A-Z]+-)?[0-9]+$")
_WITHDRAWN = re.compile(r"^Withdrawn in v\d+\.\d+\.\d+:")  # the rule cell begins with it
SUPPRESSIONS_FILE = "lint-suppressions.yaml"
_TOP_LEVEL_FILES = ("README.md", "CHANGELOG.md", SUPPRESSIONS_FILE)
_SEPARATOR_ROW = re.compile(r"^\|?\s*:?-{3,}:?\s*\|")
_FENCE = re.compile(r"^ {0,3}(```|~~~)")
_MAP_HEADERS = frozenset({"rule", "rules"})
_MAP_HEADING = "rule-to-enforcer map"
_ID_PARTS = re.compile(r"^((?:[A-Z]+-)+)([0-9]+)$")
_WILDCARD = re.compile(r"^((?:[A-Z]+-)+)\*$")
_RANGE = re.compile(r"^(\S+)\s+to\s+(\S+)$")
_ATX_HEADING = re.compile(r"^ {0,3}(#{1,6})\s+(.*)$")
_RUBRIC_HEADING = "review rubric"
_MIN_RULE_CELLS = 3  # ID, rule text, enforcer
_CELLS_WITH_PRINCIPLE = 4  # ID, rule text, principle, enforcer
RUBRIC_ID = r"R-(?:D|T)?[0-9]+[a-z]?"
_RUBRIC_CELL = re.compile(rf"^{RUBRIC_ID}$")


def split_row(line: str) -> list[str]:
    """Split a Markdown table row into stripped cells.

    A ``|`` inside a code span (between backticks) does not split.
    """
    cells: list[str] = []
    current: list[str] = []
    in_code = False
    for char in line.strip():
        if char == "`":
            in_code = not in_code
        if char == "|" and not in_code:
            cells.append("".join(current).strip())
            current = []
        else:
            current.append(char)
    cells.append("".join(current).strip())
    if cells and cells[0] == "":
        cells = cells[1:]
    if cells and cells[-1] == "":
        cells = cells[:-1]
    return cells


def parse_rules(path: Path, text: str) -> list[Rule]:
    """Return the rule rows of ``text``; ``path`` is recorded on each rule.

    Rows of a rule-to-enforcer map table (header starting ``Rule`` or ``Rules``)
    cite rules but do not define them, so they are skipped.
    """
    rules: list[Rule] = []
    in_map_table = False
    previous = ""
    for number, line in enumerate(text.split("\n"), start=1):
        if not line.lstrip().startswith("|"):
            in_map_table = False
        elif _SEPARATOR_ROW.match(line.strip()) and previous.lstrip().startswith("|"):
            header = split_row(previous)
            in_map_table = bool(header) and header[0].lower() in _MAP_HEADERS
        elif not in_map_table:
            rule = _rule_from_row(path, number, split_row(line))
            if rule is not None:
                rules.append(rule)
        previous = line
    return rules


def _rule_from_row(path: Path, number: int, cells: list[str]) -> Rule | None:
    if len(cells) < _MIN_RULE_CELLS or not _RULE_ID.match(cells[0]):
        return None
    return Rule(
        id=cells[0],
        path=path,
        line=number,
        text=cells[1],
        principle=cells[2] if len(cells) >= _CELLS_WITH_PRINCIPLE else None,
        enforcer=cells[-1],
        withdrawn=_WITHDRAWN.match(cells[1]) is not None,
    )


def _drop_notes(spec: str) -> str:
    """Remove text in parentheses (a note after an ID), keeping nesting balanced."""
    kept: list[str] = []
    depth = 0
    for char in spec:
        if char == "(":
            depth += 1
        elif char == ")" and depth > 0:
            depth -= 1
        elif depth == 0:
            kept.append(char)
    return "".join(kept)


def matching_ids(item: str, known: Sequence[str]) -> set[str]:
    """Return the IDs of ``known`` that one ID, ``A to B`` range or wildcard names.

    An item that names no known ID, or a range whose ends are unknown or of different
    prefixes, gives an empty set.
    """
    wildcard = _WILDCARD.match(item)
    if wildcard is not None:
        return {name for name in known if name.startswith(wildcard.group(1))}
    span = _RANGE.match(item)
    if span is None:
        return {item} if item in known else set()
    low, high = _ID_PARTS.match(span.group(1)), _ID_PARTS.match(span.group(2))
    if (
        low is None
        or high is None
        or low.group(1) != high.group(1)
        or span.group(1) not in known
        or span.group(2) not in known
    ):
        return set()
    first, last = int(low.group(2)), int(high.group(2))
    matched: set[str] = set()
    for name in known:
        parts = _ID_PARTS.match(name)
        if parts is None or parts.group(1) != low.group(1):
            continue
        if first <= int(parts.group(2)) <= last:
            matched.add(name)
    return matched


def expand_item(item: str, known: Sequence[str]) -> set[str]:
    """Expand one ID, ``A to B`` range or wildcard; raise ``ValueError(item)`` if none match."""
    matched = matching_ids(item, known)
    if not matched:
        raise ValueError(item)
    return matched


def spec_items(spec: str) -> list[str]:
    """Return the comma-separated items of a map cell, notes removed."""
    return [item.strip() for item in _drop_notes(spec).split(",") if item.strip()]


def expand_spec(spec: str, known: Sequence[str]) -> set[str]:
    """Return the rule IDs a rule-to-enforcer map cell names.

    Items are comma separated. An item is an ID, ``A to B`` (same prefix and
    section, inclusive by number), ``PREFIX-SECTION-*`` or ``PREFIX-*``. Text in
    parentheses is a note and is ignored. An item that names no ID in ``known``
    raises ``ValueError`` carrying that item.
    """
    expanded: set[str] = set()
    for item in spec_items(spec):
        expanded |= expand_item(item, known)
    return expanded


def prose_lines(text: str) -> list[tuple[int, str]]:
    """Return ``(line number, line)`` for the lines outside fenced code blocks."""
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


def enforcer_map(path: Path, text: str) -> list[tuple[int, str]]:
    """Return ``(line, rules cell)`` for each row of the rule-to-enforcer map table.

    The map is the first table under a heading containing "Rule-to-enforcer map";
    the result is empty when ``text`` has no such heading or no table under it.
    ``path`` is accepted for symmetry with ``parse_rules``.
    """
    del path
    rows: list[tuple[int, str]] = []
    in_heading = False
    in_table = False
    previous = ""
    last_number = 0
    for number, line in prose_lines(text):
        stripped = line.lstrip()
        if in_table and number != last_number + 1:
            break
        last_number = number
        if stripped.startswith("#"):
            if in_table:
                break
            in_heading = _MAP_HEADING in stripped.lower()
        elif not in_heading:
            pass
        elif stripped.startswith("|"):
            if in_table:
                cells = split_row(line)
                if cells:
                    rows.append((number, cells[0]))
            elif _SEPARATOR_ROW.match(stripped) and previous.lstrip().startswith("|"):
                in_table = True
        elif in_table:
            break
        previous = line
    return rows


def rubric_ids(common_text: str) -> set[str]:
    """Return the IDs in the first cell of the rows of the rubric tables in common §7.

    The rubric is the section under the heading containing "Review rubric"; it ends at
    the next heading of the same or a higher level. A first cell counts when it is
    ``R-n``, ``R-na``, ``R-Dn`` or ``R-Tn``, so a numbered-list rubric yields no IDs.
    """
    ids: set[str] = set()
    level = 0
    for _, line in prose_lines(common_text):
        heading = _ATX_HEADING.match(line)
        if heading is not None:
            depth = len(heading.group(1))
            if level and depth <= level:
                level = 0
            if not level and _RUBRIC_HEADING in heading.group(2).lower():
                level = depth
        elif level and line.lstrip().startswith("|"):
            cells = split_row(line)
            if cells and _RUBRIC_CELL.match(cells[0]):
                ids.add(cells[0])
    return ids


def decode_text(data: bytes) -> str:
    """Decode UTF-8 bytes without a BOM and with LF line endings, as text mode reads them."""
    return data.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")


def read_text(path: Path) -> str:
    """Read a UTF-8 file without a BOM and with LF line endings."""
    return decode_text(path.read_bytes())


def in_scope(relative: str) -> bool:
    """Return whether a repository path (``/`` separated) is one the checks read."""
    return (
        relative in _TOP_LEVEL_FILES
        or (relative.startswith("guidelines/") and relative.endswith(".md"))
        or relative.startswith("configs/")
    )


def repo_from_files(root: Path, files: dict[Path, str]) -> Repo:
    """Build a ``Repo`` from file texts, parsing the rules of the guidelines."""
    rules: list[Rule] = []
    guidelines_dir = root / "guidelines"
    for path, text in files.items():
        if guidelines_dir in path.parents:
            rules.extend(parse_rules(path, text))
    return Repo(root=root, files=files, rules=tuple(rules))


def load_repo(root: Path) -> Repo:
    """Read every file the checks need and parse the rules of the guidelines."""
    paths = [root / name for name in _TOP_LEVEL_FILES]
    paths += sorted((root / "guidelines").glob("**/*.md"))
    paths += sorted(p for p in (root / "configs").glob("**/*") if p.is_file())
    files = {path: read_text(path) for path in dict.fromkeys(paths) if path.is_file()}
    return repo_from_files(root, files)
