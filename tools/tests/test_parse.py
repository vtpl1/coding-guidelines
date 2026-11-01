"""Tests for the Markdown rule-table parser."""

import tempfile
import unittest
from pathlib import Path

from guidelines_check.parse import RULE_PREFIXES, load_repo, parse_rules, split_row
from tests.repo_fixture import make_repo

GO_TEXT = """# Go

| ID | Rule | Enforcer |
|---|---|---|
| GO-TOOL-1 | The toolchain must be current. | [ci] |

| ID | Rule | Principle | Enforcer |
|---|---|---|---|
| GO-PRE-1 | Every error is checked. | P-4 | [lint] errcheck |
"""

IGNORED_TEXT = """| ID | Principle | Enforcer |
|---|---|---|
| P-1 | **Explicit ownership.** Every resource has one owner. | [review] |
| R-1 | Does each resource have one owner? | [review] |
| GO-PRE-1 to GO-PRE-5 | errcheck, errorlint | lint |
| GO-PRE-1 | A real rule. | P-4 | [lint] |
"""

WITHDRAWN_TEXT = """| GEN-9 | Withdrawn in v0.5.0: superseded by GEN-10. | P-1 | [review] |
| GEN-10 | Live rule. | P-1 | [review] |
| GEN-11 | Live rule that quotes the marker "Withdrawn in v0.5.0: x" later. | P-1 | [review] |
"""


class SplitRowTests(unittest.TestCase):
    def test_split_row_keeps_pipe_inside_code_span(self) -> None:
        row = "| SH-PRE-2 | ignored in `&&`/`||` lists | P-4 | [review] |"
        self.assertEqual(
            split_row(row), ["SH-PRE-2", "ignored in `&&`/`||` lists", "P-4", "[review]"]
        )

    def test_split_row_splits_plain_cells(self) -> None:
        self.assertEqual(split_row("| a | b |"), ["a", "b"])


class ParseRulesTests(unittest.TestCase):
    def test_prefixes_are_the_eleven_rule_prefixes(self) -> None:
        self.assertEqual(
            RULE_PREFIXES,
            frozenset({"GEN", "GO", "CPP", "TS", "PY", "SH", "PB", "SEC", "OBS", "DATA", "RS"}),
        )

    def test_parse_rules_reads_rust_rows(self) -> None:
        text = "| RS-PRE-1 | Every error is checked. | P-4 | [lint] clippy |\n"
        rules = parse_rules(Path("rust.md"), text)
        self.assertEqual([r.id for r in rules], ["RS-PRE-1"])

    def test_parse_rules_reads_four_and_three_column_tables(self) -> None:
        rules = parse_rules(Path("go.md"), GO_TEXT)
        self.assertEqual(
            [(r.id, r.principle, r.enforcer) for r in rules],
            [("GO-TOOL-1", None, "[ci]"), ("GO-PRE-1", "P-4", "[lint] errcheck")],
        )

    def test_parse_rules_records_line_and_text(self) -> None:
        rules = parse_rules(Path("go.md"), GO_TEXT)
        first = rules[0]
        self.assertEqual((first.line, first.text), (5, "The toolchain must be current."))

    def test_parse_rules_ignores_principles_rubric_and_map_rows(self) -> None:
        rules = parse_rules(Path("go.md"), IGNORED_TEXT)
        self.assertEqual([r.id for r in rules], ["GO-PRE-1"])

    def test_parse_rules_skips_rows_of_rule_to_enforcer_map(self) -> None:
        text = (
            "| ID | Rule | Enforcer |\n|---|---|---|\n| SH-TOOL-2 | Format. | [lint] |\n\n"
            "| Rule | Check | Kind |\n|---|---|---|\n| SH-TOOL-2 | shfmt | lint |\n\n"
            "| Rules | Check | Kind |\n|---|---|---|\n| SH-SAF-1 | ShellCheck | lint |\n"
        )
        rules = parse_rules(Path("sh.md"), text)
        self.assertEqual([(r.id, r.line) for r in rules], [("SH-TOOL-2", 3)])

    def test_parse_rules_marks_withdrawn(self) -> None:
        rules = parse_rules(Path("common.md"), WITHDRAWN_TEXT)
        self.assertEqual(
            [(r.id, r.withdrawn) for r in rules],
            [("GEN-9", True), ("GEN-10", False), ("GEN-11", False)],
        )


class LoadRepoTests(unittest.TestCase):
    def test_load_repo_handles_crlf_and_bom(self) -> None:
        text = "| GEN-1 | First line rule. | P-1 | [review] |\n" + GO_TEXT
        with tempfile.TemporaryDirectory() as raw:
            root = make_repo(Path(raw), {"guidelines/go.md": "﻿" + text.replace("\n", "\r\n")})
            repo = load_repo(root)
            loaded = repo.files[root / "guidelines" / "go.md"]
            self.assertNotIn("\r", loaded)
            self.assertNotIn("﻿", loaded)
            self.assertEqual(
                [(r.id, r.line, r.enforcer) for r in repo.rules],
                [
                    ("GEN-1", 1, "[review]"),
                    ("GO-TOOL-1", 6, "[ci]"),
                    ("GO-PRE-1", 10, "[lint] errcheck"),
                ],
            )

    def test_load_repo_collects_expected_files(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = make_repo(
                Path(raw),
                {
                    "README.md": "r",
                    "CHANGELOG.md": "c",
                    "notes.md": "ignored",
                    "guidelines/go.md": GO_TEXT,
                    "guidelines/other.txt": "ignored",
                    "configs/README.md": "cr",
                    "configs/go/.golangci.yml": "linters: {}",
                },
            )
            names = sorted(p.relative_to(root).as_posix() for p in load_repo(root).files)
            self.assertEqual(
                names,
                [
                    "CHANGELOG.md",
                    "README.md",
                    "configs/README.md",
                    "configs/go/.golangci.yml",
                    "guidelines/go.md",
                ],
            )


if __name__ == "__main__":
    unittest.main()
