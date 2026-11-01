"""Tests for the decidable-rule content checks and the rubric ID reader."""

import tempfile
import unittest
from pathlib import Path

from guidelines_check.checks import CHECKS, ENABLED, PENDING
from guidelines_check.parse import load_repo, rubric_ids
from tests.repo_fixture import make_repo

HEADER = "| ID | Rule | Principle | Enforcer |\n|---|---|---|---|\n"
README_HEADER = "| File | Tool | Rules enforced | Extend |\n|---|---|---|---|\n"
RUBRIC = (
    "## 7. Review rubric\n\n| ID | Question |\n|---|---|\n"
    "| R-1 | Is it named well? |\n| R-3a | Is it owned? |\n| R-D1 | Is data safe? |\n"
    "| R-T1 | Is it tested? |\n"
)


def _rule(rule_id: str, text: str = "A rule.", enforcer: str = "[lint]") -> str:
    return f"| {rule_id} | {text} | P-1 | {enforcer} |\n"


def _readme(rows: str) -> str:
    return f"# Configs\n\n{README_HEADER}{rows}"


def _run(name: str, files: dict[str, str]) -> list[tuple[str, int, str]]:
    with tempfile.TemporaryDirectory() as tmp:
        root = make_repo(Path(tmp), files)
        return [(f.path.name, f.line, f.message) for f in CHECKS[name](load_repo(root))]


def _go(*rows: str) -> dict[str, str]:
    return {"guidelines/go.md": "# Go\n\n" + HEADER + "".join(rows)}


class RubricIdsTests(unittest.TestCase):
    def test_rubric_ids_reads_first_cells_under_the_review_rubric_heading(self) -> None:
        self.assertEqual(rubric_ids(RUBRIC), {"R-1", "R-3a", "R-D1", "R-T1"})

    def test_rubric_ids_ignores_other_sections_and_non_id_cells(self) -> None:
        text = (
            "## 4. General\n\n| ID | Rule |\n|---|---|\n| R-9 | outside |\n\n"
            "## 7. Review rubric\n\n1. A numbered question.\n\n| ID | Q |\n|---|---|\n"
            "| R-2 | ok |\n| GEN-1 | not a rubric ID |\n| R-2x9 | bad |\n\n"
            "## 8. Versioning\n\n| R-7 | outside |\n"
        )
        self.assertEqual(rubric_ids(text), {"R-2"})

    def test_rubric_ids_reads_tables_under_subheadings(self) -> None:
        text = "## 7. Review rubric\n\n### Data\n\n| ID | Q |\n|---|---|\n| R-D1 | ok |\n"
        self.assertEqual(rubric_ids(text), {"R-D1"})

    def test_rubric_ids_is_empty_for_a_numbered_list(self) -> None:
        text = "## 7. Review rubric\n\n1. First?\n2. Second?\n"
        self.assertEqual(rubric_ids(text), set())

    def test_rubric_ids_ignores_fenced_code(self) -> None:
        text = "## 7. Review rubric\n\n```\n| R-1 | x |\n```\n"
        self.assertEqual(rubric_ids(text), set())


class LintCitedTests(unittest.TestCase):
    def test_lint_cited_accepts_id_in_readme_column(self) -> None:
        files = _go(_rule("GO-PRE-1"))
        files["configs/README.md"] = _readme("| a | t | GO-PRE-1 | x |\n")
        self.assertEqual(_run("lint-cited", files), [])

    def test_lint_cited_accepts_range_in_configs_readme(self) -> None:
        files = _go(*(_rule(f"GO-PRE-{n}") for n in range(1, 6)))
        files["configs/README.md"] = _readme("| a | t | GO-PRE-1 to GO-PRE-5 | x |\n")
        self.assertEqual(_run("lint-cited", files), [])

    def test_lint_cited_range_endpoints_alone_do_not_cover_the_middle(self) -> None:
        files = _go(*(_rule(f"GO-PRE-{n}") for n in range(1, 4)))
        files["configs/README.md"] = _readme("| a | t | GO-PRE-1, GO-PRE-3 | x |\n")
        found = _run("lint-cited", files)
        self.assertEqual(len(found), 1)
        self.assertTrue(found[0][2].startswith("GO-PRE-2 "))

    def test_lint_cited_ignores_readme_prose(self) -> None:
        files = _go(_rule("GO-PRE-1"), _rule("GO-PRE-2"))
        files["configs/README.md"] = (
            _readme("| a | t | GO-PRE-1 | x |\n")
            + "\n## Rules no baseline file can express\n\n- GO-PRE-2 is covered by review.\n"
        )
        found = _run("lint-cited", files)
        self.assertEqual(len(found), 1)
        self.assertTrue(found[0][2].startswith("GO-PRE-2 "))

    def test_lint_cited_ignores_ids_in_other_readme_columns(self) -> None:
        files = _go(_rule("GO-PRE-1"))
        files["configs/README.md"] = _readme("| GO-PRE-1 | GO-PRE-1 | GEN-2 | GO-PRE-1 |\n")
        self.assertEqual(len(_run("lint-cited", files)), 1)

    def test_lint_cited_accepts_wildcard_in_readme_column(self) -> None:
        files = _go(_rule("GO-STY-1"), _rule("GO-STY-2"))
        files["configs/README.md"] = _readme("| a | t | GO-STY-* | x |\n")
        self.assertEqual(_run("lint-cited", files), [])

    def test_lint_cited_accepts_id_in_a_config_file(self) -> None:
        files = _go(_rule("GO-PRE-1"))
        files["configs/go/.golangci.yml"] = "# GO-PRE-1: wrap errors\n"
        self.assertEqual(_run("lint-cited", files), [])

    def test_lint_cited_reports_an_uncited_rule(self) -> None:
        files = _go(_rule("GO-PRE-1"), _rule("GO-PRE-2"))
        files["configs/README.md"] = _readme("| a | t | GO-PRE-1 | x |\n")
        found = _run("lint-cited", files)
        self.assertEqual([(name, line) for name, line, _ in found], [("go.md", 6)])
        self.assertIn("GO-PRE-2", found[0][2])

    def test_lint_cited_does_not_match_a_longer_id(self) -> None:
        files = _go(_rule("GO-PRE-1"), _rule("GO-PRE-10"))
        files["configs/go/x.yml"] = "# GO-PRE-10\n"
        found = _run("lint-cited", files)
        self.assertEqual(len(found), 1)
        self.assertTrue(found[0][2].startswith("GO-PRE-1 "))

    def test_lint_cited_expands_ranges_only_in_the_rules_enforced_column(self) -> None:
        files = _go(*(_rule(f"GO-PRE-{n}") for n in range(1, 4)))
        files["configs/README.md"] = _readme("| a | GO-PRE-1 to GO-PRE-3 | GEN-2 | x |\n")
        self.assertEqual(len(_run("lint-cited", files)), 3)

    def test_lint_cited_skips_per_language_file_and_non_lint_rules(self) -> None:
        files = _go(
            _rule("GO-PRE-1", enforcer="[lint] per language file"),
            _rule("GO-PRE-2", enforcer="[review]"),
            _rule("GO-PRE-3", enforcer="[ci]"),
        )
        self.assertEqual(_run("lint-cited", files), [])

    def test_lint_cited_skips_withdrawn_rules(self) -> None:
        files = _go(_rule("GO-PRE-1", text="Withdrawn in v0.4.0: old."))
        self.assertEqual(_run("lint-cited", files), [])

    def test_lint_cited_ignores_an_unmatched_readme_item(self) -> None:
        files = _go(_rule("GO-PRE-1"))
        files["configs/README.md"] = _readme("| a | t | GO-XYZ-*, GO-PRE-1 | x |\n")
        self.assertEqual(_run("lint-cited", files), [])


class ReviewRubricTests(unittest.TestCase):
    def _files(self, *rows: str) -> dict[str, str]:
        files = _go(*rows)
        files["guidelines/common-coding-guidelines.md"] = "# Common\n\n" + RUBRIC
        return files

    def test_review_rubric_accepts_known_ids(self) -> None:
        files = self._files(_rule("GO-PRE-1", enforcer="[review] R-1, R-D1"))
        self.assertEqual(_run("review-rubric", files), [])

    def test_review_rubric_rejects_unknown_question(self) -> None:
        files = self._files(_rule("GO-PRE-1", enforcer="[review] R-99"))
        found = _run("review-rubric", files)
        self.assertEqual(len(found), 1)
        self.assertIn("R-99", found[0][2])

    def test_review_rubric_reports_a_review_rule_naming_no_question(self) -> None:
        files = self._files(_rule("GO-PRE-1", enforcer="[review]"))
        found = _run("review-rubric", files)
        self.assertEqual(len(found), 1)
        self.assertIn("GO-PRE-1", found[0][2])

    def test_review_rubric_accepts_letter_suffix_ids(self) -> None:
        files = self._files(_rule("GO-PRE-1", enforcer="[lint] [review] R-3a, R-T1"))
        self.assertEqual(_run("review-rubric", files), [])

    def test_review_rubric_ignores_rules_without_review(self) -> None:
        files = self._files(_rule("GO-PRE-1", enforcer="[lint]"))
        self.assertEqual(_run("review-rubric", files), [])

    def test_review_rubric_reports_the_rubric_source_once_for_a_numbered_list(self) -> None:
        files = _go(
            _rule("GO-PRE-1", enforcer="[review] R-1"),
            _rule("GO-PRE-2", enforcer="[review]"),
        )
        files["guidelines/common-coding-guidelines.md"] = "## 7. Review rubric\n\n1. Q?\n"
        found = _run("review-rubric", files)
        self.assertEqual(len(found), 2)
        self.assertEqual(found[0][0], "common-coding-guidelines.md")
        self.assertIn("no rubric questions found", found[0][2])
        self.assertEqual(found[1][0], "go.md")
        self.assertIn("GO-PRE-2", found[1][2])

    def test_review_rubric_reports_a_missing_common_file_once(self) -> None:
        files = _go(_rule("GO-PRE-1", enforcer="[review] R-1"))
        found = _run("review-rubric", files)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0][0], "common-coding-guidelines.md")


class ObligationWordsTests(unittest.TestCase):
    def test_obligation_words_accepts_rfc_2119_words(self) -> None:
        files = _go(_rule("GO-PRE-1", text="A function must not panic; it may return an error."))
        self.assertEqual(_run("obligation-words", files), [])

    def test_obligation_words_reports_each_banned_word(self) -> None:
        banned = [
            "shall",
            "required to",
            "ought",
            "need to",
            "needs to",
            "have to",
            "has to",
            "mandatory",
            "recommended",
        ]
        for word in banned:
            with self.subTest(word=word):
                files = _go(_rule("GO-PRE-1", text=f"Callers {word.upper()} wrap errors."))
                found = _run("obligation-words", files)
                self.assertEqual(len(found), 1)
                self.assertIn(word, found[0][2])
                self.assertEqual(found[0][1], 5)

    def test_obligation_words_matches_whole_words_only(self) -> None:
        text = "Use a shallow copy, an oughtness check and a recommendedly named field."
        self.assertEqual(_run("obligation-words", _go(_rule("GO-PRE-1", text=text))), [])

    def test_obligation_words_skips_code_spans_and_withdrawn_rules(self) -> None:
        files = _go(
            _rule("GO-PRE-1", text="Do not use the word `shall`."),
            _rule("GO-PRE-2", text="Withdrawn in v0.4.0: it shall hold."),
        )
        self.assertEqual(_run("obligation-words", files), [])


class ShouldConditionsTests(unittest.TestCase):
    def test_should_conditions_accepts_unless_or_except(self) -> None:
        files = _go(
            _rule("GO-PRE-1", text="A function should be short unless it is a table."),
            _rule("GO-PRE-2", text="A name should not repeat its package, except in tests."),
        )
        self.assertEqual(_run("should-conditions", files), [])

    def test_should_conditions_reports_a_should_without_an_exception(self) -> None:
        files = _go(_rule("GO-PRE-1", text="A function should be short."))
        found = _run("should-conditions", files)
        self.assertEqual(len(found), 1)
        self.assertIn("GO-PRE-1", found[0][2])

    def test_should_conditions_matches_whole_words_only(self) -> None:
        files = _go(
            _rule("GO-PRE-1", text="Mind the shoulder case."),
            _rule("GO-PRE-2", text="A name should be short, with one exception."),
        )
        found = _run("should-conditions", files)
        self.assertEqual([line for _, line, _ in found], [6])

    def test_should_conditions_ignores_an_exception_word_in_a_code_span(self) -> None:
        files = _go(_rule("GO-PRE-1", text="A handler should log; do not write `except:` blocks."))
        self.assertEqual(len(_run("should-conditions", files)), 1)

    def test_should_conditions_is_case_insensitive(self) -> None:
        files = _go(_rule("GO-PRE-1", text="Should the value be cached? Unless stale."))
        self.assertEqual(_run("should-conditions", files), [])
        files = _go(_rule("GO-PRE-1", text="SHOULD cache."))
        self.assertEqual(len(_run("should-conditions", files)), 1)


class PendingTests(unittest.TestCase):
    def test_pending_checks_are_registered_but_not_enabled(self) -> None:
        self.assertEqual(
            PENDING, ("lint-cited", "review-rubric", "obligation-words", "should-conditions")
        )
        for name in PENDING:
            self.assertIn(name, CHECKS)
            self.assertNotIn(name, ENABLED)


if __name__ == "__main__":
    unittest.main()
