"""Tests for the suppression-expiry check of lint-suppressions.yaml."""

import tempfile
import unittest
from datetime import date
from pathlib import Path

from guidelines_check.checks import CHECKS, ENABLED, check_suppression_expiry
from guidelines_check.parse import load_repo
from tests.repo_fixture import make_repo

TODAY = date(2026, 11, 1)
ENTRY = (
    "- path: tools/a.py\n"
    "  linter: ruff\n"
    "  rule: S603\n"
    "  owner: repository owner\n"
    '  reason: "Approved 2026-11-01: see GEN-19"\n'
    "  expires: {expires}\n"
)


def _findings(text: str | None) -> list[tuple[str, int, str]]:
    files = {"guidelines/common-coding-guidelines.md": "# Common\n"}
    if text is not None:
        files["lint-suppressions.yaml"] = text
    with tempfile.TemporaryDirectory() as raw:
        repo = load_repo(make_repo(Path(raw), files))
        return [(f.path.name, f.line, f.message) for f in check_suppression_expiry(repo, TODAY)]


class SuppressionExpiryTests(unittest.TestCase):
    def test_entry_expiring_today_or_later_passes(self) -> None:
        text = ENTRY.format(expires="2026-11-01") + ENTRY.format(expires="2027-11-01")
        self.assertEqual(_findings(text), [])

    def test_expired_entry_is_a_finding_at_its_expires_line(self) -> None:
        text = ENTRY.format(expires="2027-01-01") + ENTRY.format(expires="2026-10-31")
        self.assertEqual(
            _findings(text),
            [
                (
                    "lint-suppressions.yaml",
                    12,
                    "entry for tools/a.py expired on 2026-10-31 (today is 2026-11-01)",
                )
            ],
        )

    def test_quoted_date_is_read(self) -> None:
        self.assertEqual(_findings(ENTRY.format(expires='"2026-10-01"'))[0][1], 6)

    def test_missing_file_and_empty_list_have_no_findings(self) -> None:
        self.assertEqual(_findings(None), [])
        self.assertEqual(_findings("# No entries.\n[]\n"), [])

    def test_entry_without_expires_is_a_finding(self) -> None:
        text = "- path: tools/a.py\n  linter: ruff\n"
        self.assertEqual(
            _findings(text),
            [("lint-suppressions.yaml", 1, "entry for tools/a.py has no 'expires:' field")],
        )

    def test_unreadable_date_is_a_finding(self) -> None:
        findings = _findings(ENTRY.format(expires="next year"))
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0][1], 6)
        self.assertIn("'next year' is not a YYYY-MM-DD date", findings[0][2])

    def test_line_of_another_shape_is_a_finding(self) -> None:
        for text in ("entries:\n  - path: a\n", "- path: a\n  nested:\n    - x\n", "path: a\n"):
            with self.subTest(text=text):
                findings = _findings(text)
                self.assertTrue(findings, text)
                self.assertTrue(
                    any("cannot parse" in message for _, _, message in findings), findings
                )

    def test_check_is_registered_and_enabled(self) -> None:
        self.assertIn("suppression-expiry", CHECKS)
        self.assertIn("suppression-expiry", ENABLED)


if __name__ == "__main__":
    unittest.main()
