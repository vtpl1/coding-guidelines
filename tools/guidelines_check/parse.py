"""Read the guidelines repository and parse its Markdown rule tables."""

import re
from pathlib import Path

from guidelines_check.model import Repo, Rule

RULE_PREFIXES: frozenset[str] = frozenset(
    {"GEN", "GO", "CPP", "TS", "PY", "SH", "PB", "SEC", "OBS", "DATA"}
)

_RULE_ID = re.compile(rf"^({'|'.join(sorted(RULE_PREFIXES))})-([A-Z]+-)?[0-9]+$")
_WITHDRAWN = re.compile(r"Withdrawn in v\d+\.\d+\.\d+:")
_TOP_LEVEL_FILES = ("README.md", "CHANGELOG.md")
_SEPARATOR_ROW = re.compile(r"^\|?\s*:?-{3,}:?\s*\|")
_MAP_HEADERS = frozenset({"rule", "rules"})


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
    if len(cells) < 3 or not _RULE_ID.match(cells[0]):
        return None
    return Rule(
        id=cells[0],
        path=path,
        line=number,
        text=cells[1],
        principle=cells[2] if len(cells) >= 4 else None,
        enforcer=cells[-1],
        withdrawn=_WITHDRAWN.search(cells[1]) is not None,
    )


def _read(path: Path) -> str:
    """Read UTF-8 text without a BOM; text mode already turns CRLF into LF."""
    return path.read_text(encoding="utf-8-sig")


def load_repo(root: Path) -> Repo:
    """Read every file the checks need and parse the rules of the guidelines."""
    paths = [root / name for name in _TOP_LEVEL_FILES]
    paths += sorted((root / "guidelines").glob("**/*.md"))
    paths += sorted(p for p in (root / "configs").glob("**/*") if p.is_file())
    files = {path: _read(path) for path in dict.fromkeys(paths) if path.is_file()}
    rules: list[Rule] = []
    guidelines_dir = root / "guidelines"
    for path, text in files.items():
        if guidelines_dir in path.parents:
            rules.extend(parse_rules(path, text))
    return Repo(root=root, files=files, rules=tuple(rules))
