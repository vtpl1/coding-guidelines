"""Tests for the unique-ids and versions checks and the command line."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from guidelines_check.checks import CHECKS, ENABLED
from guidelines_check.cli import main
from guidelines_check.parse import load_repo
from tests.repo_fixture import make_repo

COMMON = "| GEN-1 | A rule. | P-1 | [review] |\n"
GO_DUP = "| GO-PRE-1 | A rule. | P-1 | [review] |\n| GEN-1 | Again. | P-1 | [review] |\n"
GO_CLEAN = "| GO-PRE-1 | A rule. | P-1 | [review] |\n"


def _guideline(version: str) -> str:
    return f"# Title\n\n**Version:** {version} (2026-10-09).\n"


class UniqueIdsTests(unittest.TestCase):
    def test_unique_ids_reports_second_occurrence(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = make_repo(
                Path(raw),
                {
                    "guidelines/common-coding-guidelines.md": COMMON,
                    "guidelines/go-coding-guidelines.md": GO_DUP,
                },
            )
            findings = CHECKS["unique-ids"](load_repo(root))
            self.assertEqual(
                [(f.check, f.path.name) for f in findings],
                [("unique-ids", "go-coding-guidelines.md")],
            )
            self.assertEqual(findings[0].line, 2)

    def test_unique_ids_accepts_distinct_ids(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = make_repo(
                Path(raw),
                {
                    "guidelines/common-coding-guidelines.md": COMMON,
                    "guidelines/go-coding-guidelines.md": GO_CLEAN,
                },
            )
            self.assertEqual(CHECKS["unique-ids"](load_repo(root)), [])


class VersionsTests(unittest.TestCase):
    def test_versions_flags_file_that_differs_from_readme(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = make_repo(
                Path(raw),
                {
                    "README.md": _guideline("0.4.0"),
                    "CHANGELOG.md": "## 0.4.0\n",
                    "guidelines/a.md": _guideline("0.4.0"),
                    "guidelines/b.md": _guideline("0.3.0"),
                },
            )
            findings = CHECKS["versions"](load_repo(root))
            self.assertEqual([(f.check, f.path.name) for f in findings], [("versions", "b.md")])

    def test_versions_flags_missing_changelog_entry(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = make_repo(
                Path(raw),
                {
                    "README.md": _guideline("0.4.0"),
                    "CHANGELOG.md": "# Changelog\n\n## 0.3.0 (2026-10-09)\n",
                    "guidelines/a.md": _guideline("0.4.0"),
                },
            )
            findings = CHECKS["versions"](load_repo(root))
            self.assertEqual(
                [(f.check, f.path.name) for f in findings], [("versions", "CHANGELOG.md")]
            )

    def test_versions_accepts_consistent_repo(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = make_repo(
                Path(raw),
                {
                    "README.md": _guideline("0.4.0"),
                    "CHANGELOG.md": "## 0.4.0 (unreleased)\n\n## 0.3.0 (2026-10-09)\n",
                    "guidelines/a.md": _guideline("0.4.0"),
                },
            )
            self.assertEqual(CHECKS["versions"](load_repo(root)), [])

    def test_versions_accepts_unreleased_suffix(self) -> None:
        interim = "# Title\n\n**Version:** 1.0.0 (unreleased)\n"
        files = {
            "README.md": interim,
            "CHANGELOG.md": "## 1.0.0 (unreleased)\n",
            "guidelines/a.md": interim,
        }
        with tempfile.TemporaryDirectory() as raw:
            root = make_repo(Path(raw), files)
            self.assertEqual(CHECKS["versions"](load_repo(root)), [])
        with tempfile.TemporaryDirectory() as raw:
            root = make_repo(Path(raw), {**files, "guidelines/a.md": _guideline("0.4.0")})
            findings = CHECKS["versions"](load_repo(root))
            self.assertEqual([(f.check, f.path.name) for f in findings], [("versions", "a.md")])

    def test_versions_says_missing_when_readme_is_absent(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = make_repo(Path(raw), {"guidelines/a.md": _guideline("0.4.0")})
            findings = CHECKS["versions"](load_repo(root))
            self.assertEqual(
                [(f.path.name, f.message) for f in findings],
                [("README.md", "README.md is missing")],
            )

    def test_versions_flags_guideline_without_version_line(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = make_repo(
                Path(raw),
                {
                    "README.md": _guideline("0.4.0"),
                    "CHANGELOG.md": "## 0.4.0\n",
                    "guidelines/a.md": "# No version here\n",
                },
            )
            findings = CHECKS["versions"](load_repo(root))
            self.assertEqual([f.path.name for f in findings], ["a.md"])


class RegistryTests(unittest.TestCase):
    def test_every_registered_check_is_enabled_by_default(self) -> None:
        self.assertEqual(
            ENABLED,
            (
                "unique-ids",
                "versions",
                "enforcer-map",
                "links",
                "lint-cited",
                "review-rubric",
                "obligation-words",
                "should-conditions",
                "suppression-expiry",
            ),
        )
        self.assertEqual(set(ENABLED), set(CHECKS))


class CliTests(unittest.TestCase):
    def _run(self, argv: list[str]) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_cli_exit_codes(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            clean = make_repo(
                Path(raw) / "clean",
                {"guidelines/common-coding-guidelines.md": COMMON},
            )
            dup = make_repo(
                Path(raw) / "dup",
                {
                    "guidelines/common-coding-guidelines.md": COMMON,
                    "guidelines/go-coding-guidelines.md": GO_DUP,
                },
            )
            self.assertEqual(self._run(["--root", str(clean), "--check", "unique-ids"])[0], 0)
            code, out, _ = self._run(["--root", str(dup), "--check", "unique-ids"])
            self.assertEqual(code, 1)
            self.assertIn("guidelines/go-coding-guidelines.md:2: [unique-ids]", out)
            code, _, err = self._run(["--root", str(clean), "--check", "no-such-check"])
            self.assertEqual(code, 2)
            self.assertIn("no-such-check", err)

    def test_cli_rejects_nonexistent_root(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            missing = Path(raw) / "no-such-dir"
            code, out, err = self._run(["--root", str(missing)])
            self.assertEqual((code, out), (2, ""))
            self.assertIn(str(missing), err)

    def test_cli_rejects_root_without_guidelines_directory(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = make_repo(Path(raw), {"README.md": _guideline("0.4.0")})
            code, out, err = self._run(["--root", str(root)])
            self.assertEqual((code, out), (2, ""))
            self.assertIn(str(root), err)

    def test_cli_rejects_unknown_option(self) -> None:
        self.assertEqual(self._run(["--bogus"])[0], 2)

    def test_cli_file_filter_keeps_only_named_files(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            dup = make_repo(
                Path(raw),
                {
                    "guidelines/common-coding-guidelines.md": COMMON,
                    "guidelines/go-coding-guidelines.md": GO_DUP,
                },
            )
            other = str(dup / "guidelines" / "common-coding-guidelines.md")
            target = str(dup / "guidelines" / "go-coding-guidelines.md")
            self.assertEqual(
                self._run(["--root", str(dup), "--check", "unique-ids", "--file", other])[0], 0
            )
            self.assertEqual(
                self._run(["--root", str(dup), "--check", "unique-ids", "--file", target])[0], 1
            )


if __name__ == "__main__":
    unittest.main()
