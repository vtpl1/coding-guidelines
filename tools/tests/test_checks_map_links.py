"""Tests for the enforcer-map and links checks and the map-spec expander."""

import tempfile
import unittest
from pathlib import Path

from guidelines_check.checks import CHECKS, ENABLED
from guidelines_check.parse import enforcer_map, expand_spec, load_repo, matching_ids
from tests.repo_fixture import make_repo

GO_RULES = (
    "| ID | Rule | Principle | Enforcer |\n|---|---|---|---|\n"
    "| GO-TOOL-1 | A tool rule. | P-1 | [ci] |\n"
    "| GO-PRE-1 | An error rule. | P-1 | [lint] |\n"
)


def _go_file(map_rows: list[str], rules: str = GO_RULES) -> str:
    table = "| Rules | Check | Kind |\n|---|---|---|\n" + "".join(f"{row}\n" for row in map_rows)
    return f"# Go\n\n{rules}\n## 8. Rule-to-enforcer map\n\n{table}"


def _first_cell(text: str, line: int) -> str:
    return text.split("\n")[line - 1].split("|")[1].strip()


class ExpandSpecTests(unittest.TestCase):
    def test_expand_spec_ranges_wildcards_and_notes(self) -> None:
        known = ["GO-PRE-1", "GO-PRE-2", "GO-PRE-3", "GO-STY-1", "GO-STY-2", "CPP-SAF-3"]
        self.assertEqual(
            expand_spec("GO-PRE-1 to GO-PRE-3, GO-STY-*", known),
            {"GO-PRE-1", "GO-PRE-2", "GO-PRE-3", "GO-STY-1", "GO-STY-2"},
        )
        self.assertEqual(expand_spec("CPP-SAF-3 (`.at()` check)", known), {"CPP-SAF-3"})

    def test_expand_spec_ignores_ids_and_commas_inside_notes(self) -> None:
        known = ["GO-PRE-1", "GO-PRE-2"]
        self.assertEqual(expand_spec("GO-PRE-1 (see GO-PRE-2, later)", known), {"GO-PRE-1"})

    def test_expand_spec_prefix_wildcard_without_section(self) -> None:
        known = ["OBS-1", "OBS-2", "SH-PRE-1"]
        self.assertEqual(expand_spec("OBS-*", known), {"OBS-1", "OBS-2"})

    def test_expand_spec_range_stays_within_prefix_and_section(self) -> None:
        known = ["GO-PRE-1", "GO-PRE-2", "GO-SAF-2", "GO-SAF-3"]
        self.assertEqual(expand_spec("GO-PRE-1 to GO-PRE-2", known), {"GO-PRE-1", "GO-PRE-2"})
        with self.assertRaises(ValueError) as caught:
            expand_spec("GO-PRE-1 to GO-SAF-3", known)
        self.assertEqual(caught.exception.args[0], "GO-PRE-1 to GO-SAF-3")

    def test_expand_spec_rejects_unknown_items_naming_the_item(self) -> None:
        known = ["GO-PRE-1"]
        for item in ("GO-PRE-9", "GO-XYZ-*", "GO-PRE-1 to GO-PRE-9", "nonsense"):
            with self.subTest(item=item), self.assertRaises(ValueError) as caught:
                expand_spec(f"GO-PRE-1, {item}", known)
            self.assertEqual(caught.exception.args[0], item)

    def test_matching_ids_returns_an_empty_set_for_items_that_name_no_rule(self) -> None:
        known = ["GO-PRE-1", "GO-PRE-2", "GO-SAF-3"]
        self.assertEqual(matching_ids("GO-PRE-1 to GO-PRE-2", known), {"GO-PRE-1", "GO-PRE-2"})
        for item in ("GO-PRE-9", "GO-XYZ-*", "GO-PRE-1 to GO-SAF-3", "nonsense"):
            with self.subTest(item=item):
                self.assertEqual(matching_ids(item, known), set())


class EnforcerMapParseTests(unittest.TestCase):
    def test_enforcer_map_returns_rows_of_first_table_with_lines(self) -> None:
        map_rows = ["| GO-TOOL-1 | gofumpt | ci |", "| GO-PRE-1, GO-PRE-2 | errcheck | lint |"]
        text = _go_file(map_rows)
        rows = enforcer_map(Path("go.md"), text)
        self.assertEqual([cell for _, cell in rows], ["GO-TOOL-1", "GO-PRE-1, GO-PRE-2"])
        for number, cell in rows:
            self.assertEqual(_first_cell(text, number), cell)

    def test_enforcer_map_is_empty_without_the_heading(self) -> None:
        self.assertEqual(enforcer_map(Path("x.md"), GO_RULES), [])

    def test_enforcer_map_reads_only_the_first_table_under_the_heading(self) -> None:
        second = "\n| Other | T |\n|---|---|\n| GO-PRE-1 | x |\n"
        text = _go_file(["| GO-TOOL-1 | a | ci |"]) + second
        self.assertEqual([cell for _, cell in enforcer_map(Path("go.md"), text)], ["GO-TOOL-1"])

    def test_enforcer_map_ignores_hash_lines_inside_fenced_code(self) -> None:
        table = "| Rules | Check | Kind |\n|---|---|---|\n| GO-PRE-1 | x | lint |\n"
        fenced_heading = f"```\n## 8. Rule-to-enforcer map\n\n{table}```\n"
        self.assertEqual(enforcer_map(Path("go.md"), fenced_heading), [])
        comment_first = f"## 8. Rule-to-enforcer map\n\n```sh\n# a comment\n```\n\n{table}"
        found = enforcer_map(Path("go.md"), comment_first)
        self.assertEqual([cell for _, cell in found], ["GO-PRE-1"])


class EnforcerMapCheckTests(unittest.TestCase):
    def _run(self, files: dict[str, str]) -> list[tuple[str, int, str]]:
        with tempfile.TemporaryDirectory() as raw:
            repo = load_repo(make_repo(Path(raw), files))
            return [(f.path.name, f.line, f.message) for f in CHECKS["enforcer-map"](repo)]

    def test_enforcer_map_reports_rule_missing_from_map(self) -> None:
        text = _go_file(["| GO-PRE-1 | errcheck | lint |"])
        findings = self._run({"guidelines/go-coding-guidelines.md": text})
        self.assertEqual(len(findings), 1)
        name, line, message = findings[0]
        self.assertEqual(name, "go-coding-guidelines.md")
        self.assertIn("GO-TOOL-1", message)
        self.assertEqual(_first_cell(text, line), "GO-TOOL-1")

    def test_enforcer_map_reports_unknown_id_in_map(self) -> None:
        text = _go_file(["| GO-TOOL-1, GO-PRE-1 | a | ci |", "| GO-PRE-9 | b | lint |"])
        findings = self._run({"guidelines/go-coding-guidelines.md": text})
        self.assertEqual(len(findings), 1)
        _, line, message = findings[0]
        self.assertIn("GO-PRE-9", message)
        self.assertEqual(_first_cell(text, line), "GO-PRE-9")

    def test_enforcer_map_accepts_complete_map_and_skips_withdrawn_rules(self) -> None:
        rules = GO_RULES + "| GO-PRE-2 | Withdrawn in v0.4.0: gone. | P-1 | [lint] |\n"
        text = _go_file(["| GO-TOOL-1, GO-PRE-1 | a | ci |"], rules)
        self.assertEqual(self._run({"guidelines/go-coding-guidelines.md": text}), [])

    def test_enforcer_map_does_not_need_a_map_in_the_common_file(self) -> None:
        self.assertEqual(self._run({"guidelines/common-coding-guidelines.md": GO_RULES}), [])

    def test_enforcer_map_reports_a_language_file_without_a_map(self) -> None:
        text = "# Go\n\n" + GO_RULES
        findings = self._run({"guidelines/go-coding-guidelines.md": text})
        self.assertEqual(
            findings,
            [
                (
                    "go-coding-guidelines.md",
                    1,
                    "no rule-to-enforcer map table (a heading containing "
                    "'Rule-to-enforcer map' with a table under it)",
                )
            ],
        )

    def test_enforcer_map_reports_a_map_heading_without_a_table(self) -> None:
        text = "# Go\n\n" + GO_RULES + "\n## 8. Rule-to-enforcer map\n\nTo do.\n"
        findings = self._run({"guidelines/go-coding-guidelines.md": text})
        self.assertEqual(
            [(name, line) for name, line, _ in findings], [("go-coding-guidelines.md", 1)]
        )

    def test_enforcer_map_does_not_accept_an_id_defined_in_another_file(self) -> None:
        other = "| GEN-1 | A rule. | P-1 | [review] |\n"
        text = _go_file(["| GO-TOOL-1, GO-PRE-1, GEN-1 | a | ci |"])
        findings = self._run(
            {
                "guidelines/go-coding-guidelines.md": text,
                "guidelines/common-coding-guidelines.md": other,
            }
        )
        self.assertEqual(len(findings), 1)
        self.assertIn("GEN-1", findings[0][2])


class LinksCheckTests(unittest.TestCase):
    def _run(self, files: dict[str, str]) -> list[tuple[str, int, str]]:
        with tempfile.TemporaryDirectory() as raw:
            repo = load_repo(make_repo(Path(raw), files))
            return [(f.path.name, f.line, f.message) for f in CHECKS["links"](repo)]

    def test_links_reports_missing_file_and_missing_anchor(self) -> None:
        readme = (
            "# R\n\n[x](missing.md)\n[y](guidelines/other.md#no-such-heading)\n"
            "[z](https://example.com)\n[ok](guidelines/other.md#real-heading)\n"
        )
        other = "# Other\n\n## Real heading\n"
        findings = self._run({"README.md": readme, "guidelines/other.md": other})
        self.assertEqual([line for _, line, _ in findings], [3, 4])
        self.assertIn("missing.md", findings[0][2])
        self.assertIn("no-such-heading", findings[1][2])

    def test_links_uses_github_heading_slugs(self) -> None:
        text = (
            "[a](#5-adopting-these-guidelines-in-a-project)\n[b](#nope)\n"
            "\n## 5. Adopting these guidelines in a project\n"
        )
        findings = self._run({"README.md": text})
        self.assertEqual([(line, "nope" in msg) for _, line, msg in findings], [(2, True)])

    def test_links_slug_rules_punctuation_code_and_duplicates(self) -> None:
        text = (
            "## 3.3 Logging, metrics & `tracing`\n## Same\n## Same\n"
            "[a](#33-logging-metrics--tracing)\n[b](#same-1)\n[c](#same-2)\n"
        )
        findings = self._run({"README.md": text})
        self.assertEqual([("same-2" in msg) for _, _, msg in findings], [True])

    def test_links_ignores_links_in_code_spans_and_fences(self) -> None:
        text = "`[x](missing.md)`\n```\n[y](missing.md)\n# [z](#nope)\n```\n"
        self.assertEqual(self._run({"README.md": text}), [])

    def test_links_resolve_relative_to_the_file_and_accept_directories(self) -> None:
        files = {
            "guidelines/a.md": "[b](b.md#top)\n[up](../README.md)\n[dir](../configs/)\n",
            "guidelines/b.md": "# Top\n",
            "README.md": "# R\n",
            "configs/README.md": "# C\n",
        }
        self.assertEqual(self._run(files), [])

    def test_links_are_case_sensitive_like_github(self) -> None:
        files = {
            "README.md": (
                "[a](Readme.md)\n[b](guidelines/A.md)\n[c](Guidelines/a.md)\n[d](README.md)\n"
            ),
            "guidelines/a.md": "# A\n",
        }
        findings = self._run(files)
        self.assertEqual([line for _, line, _ in findings], [1, 2, 3])

    def test_links_checks_files_outside_the_loaded_set(self) -> None:
        files = {
            "README.md": "[d](docs/design.md#intro)\n[e](docs/none.md)\n",
            "docs/design.md": "# Intro\n",
        }
        findings = self._run(files)
        self.assertEqual([(line, "none.md" in msg) for _, line, msg in findings], [(2, True)])


class EnabledTests(unittest.TestCase):
    def test_new_checks_are_enabled_by_default(self) -> None:
        self.assertIn("enforcer-map", ENABLED)
        self.assertIn("links", ENABLED)


if __name__ == "__main__":
    unittest.main()
