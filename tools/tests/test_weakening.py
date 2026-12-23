"""Tests for gate-weakening detection, the release check and the report command."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from guidelines_check.cli import main
from guidelines_check.gitref import (
    GitMissingError,
    RefError,
    default_base,
    load_repo_at,
    run_git,
)
from guidelines_check.model import Finding
from guidelines_check.parse import load_repo
from guidelines_check.weakening import Change, Kind, check_release, find_changes, render_report
from tests.repo_fixture import make_repo

GIT_MISSING = "git is not installed"
GO_PATH = "guidelines/go-coding-guidelines.md"
README = "# Guidelines\n\n**Version:** 0.3.0 (2026-10-09).\n"
CHANGELOG = "# Changelog\n\n## 0.3.0 (2026-10-09)\n\n- Initial.\n"


def _go(rows: list[str]) -> str:
    header = "| ID | Rule | Principle | Enforcer |\n|---|---|---|---|\n"
    return "# Go\n\n" + header + "".join(f"{row}\n" for row in rows)


BASE_ROWS = [
    "| GO-PRE-1 | Every error is checked. | P-4 | [lint] errcheck |",
    "| GO-PRE-2 | Functions must be at most 60 lines. | P-1 | [lint] funlen, [review] |",
    "| GO-PRE-3 | Pinned at v2.14.0 on 2026-10-09 and must stay so. | P-1 | [ci] |",
    "| GO-PRE-4 | A plain rule. | P-1 | [test] |",
]


def _git(root: Path, *args: str) -> None:
    identity = ["-c", "user.name=test", "-c", "user.email=test@example.invalid"]
    unsigned = ["-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false"]
    try:
        run_git(root, *identity, *unsigned, *args)
    except GitMissingError as failure:
        raise AssertionError(GIT_MISSING) from failure


def _git_repo(
    tmp: Path, rows: list[str] = BASE_ROWS, readme: str = README, tagged: bool = True
) -> Path:
    root = make_repo(tmp, {"README.md": readme, "CHANGELOG.md": CHANGELOG, GO_PATH: _go(rows)})
    _git(root, "init", "-q")
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "base")
    if tagged:
        _git(root, "tag", "v0.3.0")
    return root


def _rewrite(root: Path, rows: list[str]) -> None:
    make_repo(root, {GO_PATH: _go(rows)})


def _changes(root: Path) -> list[Change]:
    return find_changes(load_repo_at(root, "v0.3.0"), load_repo(root))


def _kinds(root: Path) -> list[str]:
    return [change.kind for change in _changes(root)]


def _run(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class FindChangesTests(unittest.TestCase):
    def test_unchanged_repo_reports_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            self.assertEqual(_changes(_git_repo(Path(raw))), [])

    def test_deleted_rule_reported(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = _git_repo(Path(raw))
            _rewrite(root, BASE_ROWS[1:])
            self.assertEqual(_kinds(root), ["deleted"])
            self.assertEqual(_changes(root)[0].rule_id, "GO-PRE-1")

    def test_withdrawn_rule_reported(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = _git_repo(Path(raw))
            gone = "| GO-PRE-1 | Withdrawn in v0.4.0: moved. | P-4 | none |"
            _rewrite(root, [gone, *BASE_ROWS[1:]])
            self.assertEqual(_kinds(root), ["withdrawn"])

    def test_lint_to_review_reported(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = _git_repo(Path(raw))
            weaker = "| GO-PRE-1 | Every error is checked. | P-4 | [review] |"
            _rewrite(root, [weaker, *BASE_ROWS[1:]])
            self.assertEqual(_kinds(root), ["enforcer-weakened"])

    def test_added_enforcer_mark_not_reported(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = _git_repo(Path(raw))
            stronger = "| GO-PRE-1 | Every error is checked. | P-4 | [lint] errcheck, [test] |"
            _rewrite(root, [stronger, *BASE_ROWS[1:]])
            self.assertEqual(_kinds(root), [])

    def test_must_to_should_reported(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = _git_repo(Path(raw))
            softer = BASE_ROWS[2].replace("must stay", "should stay")
            _rewrite(root, [*BASE_ROWS[:2], softer, BASE_ROWS[3]])
            self.assertEqual(_kinds(root), ["obligation-weakened"])

    def test_threshold_change_reported(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = _git_repo(Path(raw))
            looser = BASE_ROWS[1].replace("at most 60", "at most 80")
            _rewrite(root, [BASE_ROWS[0], looser, *BASE_ROWS[2:]])
            self.assertEqual(_kinds(root), ["number-changed"])

    def test_tool_version_bump_not_reported(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = _git_repo(Path(raw))
            bumped = BASE_ROWS[2].replace("v2.14.0 on 2026-10-09", "v2.15.0 on 2026-11-01")
            _rewrite(root, [*BASE_ROWS[:2], bumped, BASE_ROWS[3]])
            self.assertEqual(_changes(root), [])

    def test_decimal_threshold_change_reported(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            rows = [*BASE_ROWS[:3], "| GO-PRE-4 | Waits at most 0.5 s. | P-1 | [test] |"]
            root = _git_repo(Path(raw), rows)
            _rewrite(root, [*BASE_ROWS[:3], rows[3].replace("0.5 s", "0.9 s")])
            self.assertEqual(_kinds(root), ["number-changed"])

    def test_product_and_tool_version_bumps_not_reported(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            rows = [*BASE_ROWS[:3], "| GO-PRE-4 | Built with Go 1.27 and v2.14.0. | P-1 | [test] |"]
            root = _git_repo(Path(raw), rows)
            bumped = rows[3].replace("Go 1.27", "Go 1.28").replace("v2.14.0", "v2.15.0")
            _rewrite(root, [*BASE_ROWS[:3], bumped])
            self.assertEqual(_changes(root), [])

    def test_rule_ids_and_link_targets_are_not_numbers(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = _git_repo(Path(raw))
            moved = BASE_ROWS[3].replace(
                "A plain rule.", "A plain rule, see GEN-14 and [doc](https://example.invalid/v/3)."
            )
            _rewrite(root, [*BASE_ROWS[:3], moved])
            self.assertEqual(_changes(root), [])

    def test_new_rule_not_reported(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = _git_repo(Path(raw))
            added = "| GO-PRE-5 | A new rule must hold 3 things. | P-1 | [review] |"
            _rewrite(root, [*BASE_ROWS, added])
            self.assertEqual(_changes(root), [])


class GitRefTests(unittest.TestCase):
    def test_missing_ref_raises_ref_error_naming_it(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = _git_repo(Path(raw))
            with self.assertRaises(RefError) as caught:
                load_repo_at(root, "v9.9.9")
            self.assertEqual(caught.exception.ref, "v9.9.9")

    def test_option_like_ref_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = _git_repo(Path(raw))
            with self.assertRaises(RefError):
                load_repo_at(root, "--output=x")

    def test_default_base_is_newest_reachable_tag(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = _git_repo(Path(raw))
            self.assertEqual(default_base(root), "v0.3.0")

    def test_load_repo_at_reads_committed_content_not_working_tree(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = _git_repo(Path(raw))
            _rewrite(root, BASE_ROWS[1:])
            base = load_repo_at(root, "v0.3.0")
            self.assertEqual(next(rule.id for rule in base.rules), "GO-PRE-1")
            self.assertEqual(base.root, root)


def _release(
    changes: list[Change],
    base_version: str,
    head_version: str,
    changelog: str,
    base_changelog: str = CHANGELOG,
) -> list[Finding]:
    return check_release(changes, base_version, head_version, changelog, base_changelog)


class CheckReleaseTests(unittest.TestCase):
    DELETED = Change("deleted", "GO-PRE-1", "Every error is checked.", "")
    NUMBER = Change("number-changed", "GO-PRE-2", "60", "80")

    def test_every_non_number_kind_needs_a_major_bump(self) -> None:
        mentioned = "# Changelog\n\n## 0.4.0\n\n- GO-PRE-1 changed.\n\n## 0.3.0\n"
        kinds: tuple[Kind, ...] = (
            "deleted",
            "withdrawn",
            "enforcer-weakened",
            "obligation-weakened",
        )
        for kind in kinds:
            change = Change(kind, "GO-PRE-1", "before", "after")
            with self.subTest(kind=kind):
                findings = _release([change], "0.3.0", "0.4.0", mentioned)
                self.assertEqual(len(findings), 1)
                self.assertIn("MAJOR", findings[0].message)
                self.assertEqual(_release([change], "0.3.0", "1.0.0", mentioned), [])

    def test_stale_section_naming_the_rule_is_a_finding(self) -> None:
        base_log = "# Changelog\n\n## 0.3.0\n\n- GO-PRE-2 limit set.\n"
        stale = "# Changelog\n\n## 0.3.0\n\n- GO-PRE-2 limit set.\n"
        self.assertEqual(len(_release([self.NUMBER], "0.3.0", "0.3.0", stale, base_log)), 1)

    def test_new_top_section_naming_the_rule_passes(self) -> None:
        base_log = "# Changelog\n\n## 0.3.0\n\n- GO-PRE-2 limit set.\n"
        fresh = "# Changelog\n\n## 0.4.0 (unreleased)\n\n- GO-PRE-2 raised.\n\n## 0.3.0\n"
        self.assertEqual(_release([self.NUMBER], "0.3.0", "0.4.0", fresh, base_log), [])

    def test_check_release_requires_major_and_changelog(self) -> None:
        minor = "# Changelog\n\n## 0.4.0\n\n- Removed GO-PRE-1.\n"
        self.assertNotEqual(_release([self.DELETED], "0.3.0", "0.4.0", minor), [])
        major = "# Changelog\n\n## 1.0.0\n\n- Removed GO-PRE-1.\n\n## 0.3.0\n"
        self.assertEqual(_release([self.DELETED], "0.3.0", "1.0.0", major), [])

    def test_major_without_changelog_mention_is_a_finding(self) -> None:
        silent = "# Changelog\n\n## 1.0.0\n\n- Something else.\n"
        findings = _release([self.DELETED], "0.3.0", "1.0.0", silent)
        self.assertEqual(len(findings), 1)
        self.assertIn("GO-PRE-1", findings[0].message)

    def test_number_change_needs_only_the_mention_in_the_newest_section(self) -> None:
        newest = "# Changelog\n\n## 0.4.0 (unreleased)\n\n- GO-PRE-2 limit raised.\n\n## 0.3.0\n"
        self.assertEqual(_release([self.NUMBER], "0.3.0", "0.4.0", newest), [])

    def test_number_change_mentioned_only_in_older_section_is_a_finding(self) -> None:
        older = "# Changelog\n\n## 0.4.0 (unreleased)\n\n- Other.\n\n## 0.3.0\n\n- GO-PRE-2.\n"
        self.assertEqual(len(_release([self.NUMBER], "0.3.0", "0.4.0", older)), 1)

    def test_rule_id_prefix_of_another_id_does_not_count(self) -> None:
        text = "# Changelog\n\n## 0.4.0\n\n- GO-PRE-20 changed.\n"
        self.assertEqual(len(_release([self.NUMBER], "0.3.0", "0.4.0", text)), 1)

    def test_changelog_without_sections_is_a_finding(self) -> None:
        self.assertEqual(len(_release([self.NUMBER], "0.3.0", "0.4.0", "# Changelog\n")), 1)

    def test_no_changes_no_findings(self) -> None:
        self.assertEqual(_release([], "0.3.0", "0.4.0", ""), [])


class RenderReportTests(unittest.TestCase):
    def test_empty_report_names_the_base_ref(self) -> None:
        text = render_report([], "v0.3.0")
        self.assertIn("# Gate-weakening report", text)
        self.assertIn("No gate-weakening changes since v0.3.0.", text)

    def test_report_has_one_row_per_change_and_escapes_pipes(self) -> None:
        changes = [
            Change("deleted", "GO-PRE-1", "a | b", ""),
            Change("number-changed", "GO-PRE-2", "60", "80"),
        ]
        text = render_report(changes, "v0.3.0")
        rows = [line for line in text.split("\n") if line.startswith("| GO-PRE")]
        self.assertEqual(len(rows), 2)
        self.assertIn("a \\| b", rows[0])
        self.assertNotIn("No gate-weakening changes", text)


class ReportCommandTests(unittest.TestCase):
    def test_report_missing_base_ref_exits_2(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            repo = _git_repo(Path(raw))
            code, _, err = _run(["--root", str(repo), "report", "--base", "v9.9.9"])
            self.assertEqual(code, 2)
            self.assertIn("v9.9.9", err)

    def test_report_without_any_tag_exits_2(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            repo = _git_repo(Path(raw), tagged=False)
            code, _, err = _run(["--root", str(repo), "report"])
            self.assertEqual(code, 2)
            self.assertIn("--base", err)

    def test_report_outside_a_git_repository_exits_2_with_git_error(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            repo = make_repo(Path(raw), {"README.md": README, GO_PATH: _go(BASE_ROWS)})
            code, _, err = _run(["--root", str(repo), "report", "--base", "v0.3.0"])
            self.assertEqual(code, 2)
            self.assertNotIn("ref not found", err)
            self.assertIn("git", err)

    def test_report_with_readme_without_version_exits_2(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            repo = _git_repo(Path(raw), readme="# Guidelines\n")
            code, _, err = _run(["--root", str(repo), "report", "--base", "v0.3.0"])
            self.assertEqual(code, 2)
            self.assertIn("Version", err)
            make_repo(repo, {"README.md": README})
            _git(repo, "commit", "-q", "-am", "version", "--allow-empty")
            _git(repo, "tag", "v0.3.1")
            make_repo(repo, {"README.md": "# Guidelines\n"})
            code, _, err = _run(["--root", str(repo), "report", "--base", "v0.3.1"])
            self.assertEqual(code, 2)
            self.assertIn("working tree", err)

    def test_report_without_changes_exits_0(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            repo = _git_repo(Path(raw))
            code, out, _ = _run(["--root", str(repo), "report", "--base", "v0.3.0"])
            self.assertEqual(code, 0)
            self.assertIn("No gate-weakening changes since v0.3.0.", out)

    def test_report_defaults_base_to_newest_tag(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            repo = _git_repo(Path(raw))
            code, out, _ = _run(["--root", str(repo), "report"])
            self.assertEqual(code, 0)
            self.assertIn("since v0.3.0", out)

    def test_report_lists_changes_and_writes_summary(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            repo = _git_repo(Path(raw) / "repo")
            _rewrite(repo, BASE_ROWS[1:])
            make_repo(repo, {"README.md": README.replace("0.3.0", "1.0.0")})
            make_repo(repo, {"CHANGELOG.md": "# Changelog\n\n## 1.0.0\n\n- Removed GO-PRE-1.\n"})
            summary = Path(raw) / "summary.md"
            summary.write_text("earlier\n", encoding="utf-8")
            argv = ["--root", str(repo), "report", "--base", "v0.3.0", "--summary", str(summary)]
            code, out, _ = _run(argv)
            self.assertEqual(code, 0)
            self.assertIn("GO-PRE-1", out)
            written = summary.read_text(encoding="utf-8")
            self.assertTrue(written.startswith("earlier\n"))
            self.assertIn("# Gate-weakening report", written)
            self.assertIn("GO-PRE-1", written)

    def test_report_exits_1_when_weakening_is_not_released_as_major(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            repo = _git_repo(Path(raw))
            _rewrite(repo, BASE_ROWS[1:])
            code, out, _ = _run(["--root", str(repo), "report", "--base", "v0.3.0"])
            self.assertEqual(code, 1)
            self.assertIn("[release]", out)
            self.assertIn("GO-PRE-1", out)

    def test_check_release_allows_loosening_with_major_and_changelog(self) -> None:
        loosened = [BASE_ROWS[0], BASE_ROWS[1].replace("must", "should"), *BASE_ROWS[2:]]
        changelog = "# Changelog\n\n## 1.0.0 (unreleased)\n\n- GO-PRE-2 loosened.\n\n"
        for head, expected in (("1.0.0 (unreleased)", 0), ("0.5.0", 1)):
            with self.subTest(head=head), tempfile.TemporaryDirectory() as raw:
                base_readme = README.replace("0.3.0 (2026-10-09)", "0.4.0")
                repo = _git_repo(Path(raw), readme=base_readme)
                _rewrite(repo, loosened)
                make_repo(
                    repo,
                    {
                        "README.md": README.replace("0.3.0 (2026-10-09)", head),
                        "CHANGELOG.md": changelog + CHANGELOG.split("\n\n", 1)[1],
                    },
                )
                code, out, _ = _run(["--root", str(repo), "report", "--base", "v0.3.0"])
                self.assertIn("GO-PRE-2", out)
                self.assertEqual(out.count("[release]"), expected)
                self.assertEqual(code, expected)

    def test_summary_also_gets_the_release_findings(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            repo = _git_repo(Path(raw) / "repo")
            _rewrite(repo, BASE_ROWS[1:])
            summary = Path(raw) / "summary.md"
            argv = ["--root", str(repo), "report", "--base", "v0.3.0", "--summary", str(summary)]
            code, _, _ = _run(argv)
            self.assertEqual(code, 1)
            written = summary.read_text(encoding="utf-8")
            self.assertIn("[release]", written)
            self.assertIn("MAJOR", written)


if __name__ == "__main__":
    unittest.main()
