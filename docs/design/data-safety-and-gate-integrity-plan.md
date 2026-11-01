# Data safety and gate integrity (v0.4.0) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Release v0.4.0 of the coding guidelines: principle P-13 and the `DATA-` rules, rules every verifier session can decide, the gate-integrity rules GEN-14 to GEN-19, and a self-check that guards this repository and reports every gate-weakening change.

**Architecture:** A small Python package, `tools/guidelines_check`, parses the rule tables of `guidelines/*.md` and runs named checks over them. It is built first (Tasks 1 to 5) and becomes the test for every document task that follows: each document task ends when the checks for the files it touched pass. A second command compares the repository with a base git ref and prints the gate-weakening report the owner reads (detection only in v0.4.0).

**Tech Stack:** Python 3.12+ standard library only at run time (`argparse`, `dataclasses`, `pathlib`, `re`, `subprocess`, `unittest`); ruff 0.16.10 and mypy 2.4.0 for linting the tool; Git; GitHub Actions; Markdown.

**Spec:** `docs/design/data-safety-and-gate-integrity-design.md`

## Global Constraints

- Release version **0.4.0**, MINOR: this release only adds, tightens or reclassifies rules. A rule that cannot be made decidable without loosening stays unchanged and is listed for a later MAJOR release (design §7.2).
- No AI attribution in any file, commit message or pull request text. Commits are made under the configured owner identity; no `Co-Authored-By` lines.
- Rule rows keep the repository format: `| ID | Rule | Principle | Enforcer |` (tools and style tables: `| ID | Rule | Enforcer |`); enforcer marks `[lint]`, `[ci]`, `[test]`, `[review]`; RFC 2119 words only (must, must not, should, should not, may).
- Every "should" rule states its exception with the word **unless** or **except** (design §8.2).
- A rule ID is never reused or renumbered (common §8). New rules take the next free number in their section.
- Each tool, lint rule or setting cited in a guideline is verified against its current official documentation or release page during the task, and cited with a link and the date checked ("on 2026-11-01"). Never cite a version from memory.
- Prefixes that are rules: `GEN`, `GO`, `CPP`, `TS`, `PY`, `SH`, `PB`, `SEC`, `OBS`, `DATA`. `P-n` are principles. Rubric questions are `R-n` (optionally a letter, `R-3a`), `R-Dn` and `R-Tn`.
- The checker follows the Python guidelines: package with `pyproject.toml`, thin `main()`, full annotations, mypy strict, ruff baseline from `configs/python/ruff.toml`, subprocess with an argument list, `check=True` and a `timeout`, `encoding="utf-8"` on every text `open`.
- No project, product or customer names in any file.
- Project-side scanners for the `[ci]` parts of GEN-14, GEN-16 and GEN-18 are not shipped in v0.4.0: each language file names the check a project runs, and the scanners are left to piece 3 (adoption) **[builder call, design §10]**.
- The audit table is committed as `docs/design/data-safety-and-gate-integrity-audit.md` and linked from the pull request, instead of living only in the pull request description (design §7.2), so it survives in the repository **[builder call]**.

## Review Focus

1. **A pipe inside a code span in a table cell** (`` `&&`/`||` `` in SH-PRE-2): the row must split into the right cells; a naive `split("|")` misreads the enforcer. Test in Task 1.
2. **Map cells that use ranges, wildcards and notes** (`GO-PRE-1 to GO-PRE-5`, `SH-PRE-*`, ``CPP-SAF-3 (`.at()` check)``): every form must expand to the right IDs, and an ID in a note must not count as a separate map entry. Test in Task 2.
3. **Tool versions and dates in rule text** (`v2.14.0 on 2026-10-09`): a version bump must not be reported as a changed number, but a threshold change (`60` to `80`) must be. Test in Task 3.
4. **Missing base ref** (a shallow CI clone with no tags, or a typo in `--base`): the report must exit 2 with a message naming the ref, never pass silently. Test in Task 3.
5. **Windows checkouts**: files read with `\r\n` line endings or a UTF-8 BOM must parse the same as LF. Test in Task 1.

---

### Task 1: Checker foundation: rule parser, CLI, unique IDs and versions

**Files:**
- Create: `tools/pyproject.toml`, `tools/guidelines_check/__init__.py`, `tools/guidelines_check/__main__.py`, `tools/guidelines_check/model.py`, `tools/guidelines_check/parse.py`, `tools/guidelines_check/checks.py`, `tools/guidelines_check/cli.py`
- Test: `tools/tests/__init__.py`, `tools/tests/repo_fixture.py`, `tools/tests/test_parse.py`, `tools/tests/test_checks_basic.py`

**Interfaces:**
- Produces:
  - `model.Rule` (frozen dataclass, slots): `id: str`, `path: Path`, `line: int`, `text: str`, `principle: str | None`, `enforcer: str`, `withdrawn: bool`
  - `model.Finding` (frozen dataclass, slots): `check: str`, `path: Path`, `line: int`, `message: str`; `def render(self, root: Path) -> str` returns `"<relative path>:<line>: [<check>] <message>"`
  - `model.Repo` (frozen dataclass): `root: Path`, `files: dict[Path, str]` (every tracked `.md` under `guidelines/`, plus `README.md`, `CHANGELOG.md`, `configs/README.md`, and every file under `configs/`), `rules: tuple[Rule, ...]`
  - `parse.RULE_PREFIXES: frozenset[str]` (the ten rule prefixes)
  - `parse.split_row(line: str) -> list[str]` (cells of a Markdown table row; `|` inside a code span does not split)
  - `parse.parse_rules(path: Path, text: str) -> list[Rule]`
  - `parse.load_repo(root: Path) -> Repo` (reads text with `encoding="utf-8-sig"`, normalises `\r\n` to `\n`)
  - `checks.Check = Callable[[Repo], list[Finding]]`; `checks.CHECKS: dict[str, Check]`; `checks.ENABLED: tuple[str, ...]` (checks run when none are named)
  - `cli.main(argv: Sequence[str] | None = None) -> int`: `python -m guidelines_check [--root PATH] [--check NAME ...] [--file PATH ...]`; prints findings, returns 0 (none), 1 (findings), 2 (usage error). `--file` keeps only findings in those files. Default `--root` is the repository root (`Path(__file__).resolve().parents[2]`).

- [ ] **Step 1: Write `tests/repo_fixture.py`**: `def make_repo(tmp: Path, files: dict[str, str]) -> Path` writes the files under `tmp` and returns it. Every test builds its own small repository with it.

- [ ] **Step 2: Write the failing parser tests in `tests/test_parse.py`**

```python
def test_split_row_keeps_pipe_inside_code_span(self) -> None:
    row = "| SH-PRE-2 | ignored in `&&`/`||` lists | P-4 | [review] |"
    self.assertEqual(split_row(row), ["SH-PRE-2", "ignored in `&&`/`||` lists", "P-4", "[review]"])

def test_parse_rules_reads_four_and_three_column_tables(self) -> None:
    # one GO-PRE-1 row (4 cells) and one GO-TOOL-1 row (3 cells)
    rules = parse_rules(Path("go.md"), TEXT)
    self.assertEqual([(r.id, r.principle, r.enforcer) for r in rules],
                     [("GO-TOOL-1", None, "[ci]"), ("GO-PRE-1", "P-4", "[lint] errcheck")])

def test_parse_rules_ignores_principles_rubric_and_map_rows(self) -> None:
    # rows starting P-1, R-1 and "GO-PRE-1 to GO-PRE-5" produce no Rule
    ...
def test_parse_rules_marks_withdrawn(self) -> None:
    # a row whose text contains "Withdrawn in v0.5.0:" has withdrawn=True
    ...
def test_load_repo_handles_crlf_and_bom(self) -> None:
    # same file written with "\r\n" and a BOM parses to the same rules as LF
    ...
```

A rule row is a table row whose first cell matches `^(GEN|GO|CPP|TS|PY|SH|PB|SEC|OBS|DATA)-([A-Z]+-)?[0-9]+$`.

- [ ] **Step 3: Run them to verify they fail**

Run (from `tools/`): `python -m unittest tests.test_parse -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'guidelines_check'`

- [ ] **Step 4: Implement `model.py`, `parse.py`**, then run Step 3 again. Expected: PASS.

- [ ] **Step 5: Write the failing check tests in `tests/test_checks_basic.py`**

```python
def test_unique_ids_reports_second_occurrence(self) -> None:
    # GEN-1 defined in common and again in go.md -> one finding at the go.md line
    self.assertEqual([(f.check, f.path.name) for f in CHECKS["unique-ids"](repo)],
                     [("unique-ids", "go-coding-guidelines.md")])

def test_versions_flags_file_that_differs_from_readme(self) -> None:
    # README "**Version:** 0.4.0", one guideline "**Version:** 0.3.0" -> one finding on that file
    ...
def test_versions_flags_missing_changelog_entry(self) -> None:
    # README 0.4.0, CHANGELOG has only "## 0.3.0" -> finding on CHANGELOG.md
    ...
def test_cli_exit_codes(self) -> None:
    self.assertEqual(main(["--root", str(clean), "--check", "unique-ids"]), 0)
    self.assertEqual(main(["--root", str(dup), "--check", "unique-ids"]), 1)
    self.assertEqual(main(["--root", str(clean), "--check", "no-such-check"]), 2)
```

The version line is `**Version:** X.Y.Z` at the start of a line; the CHANGELOG entry is a heading `## X.Y.Z`.

- [ ] **Step 6: Run them to verify they fail**, implement `checks.py` (`unique-ids`, `versions`; `ENABLED = ("unique-ids", "versions")`), `cli.py`, `__main__.py` (`raise SystemExit(main())`), and `pyproject.toml` (`name = "guidelines-check"`, `requires-python = ">=3.12"`, no dependencies). Run: `python -m unittest discover -s tests -v`. Expected: PASS.

- [ ] **Step 7: Run on this repository**

Run (from `tools/`): `python -m guidelines_check`
Expected: exit 0. If either check reports a real defect in the guidelines, fix the guideline text in this task.

- [ ] **Step 8: Commit**: `git add tools && git commit -m "Add guidelines self-check: rule parser, unique IDs, versions"`

### Task 2: Enforcer-map and link checks; fix the existing findings

**Files:**
- Modify: `tools/guidelines_check/parse.py`, `tools/guidelines_check/checks.py`
- Modify: any `guidelines/*.md`, `README.md`, `configs/README.md` the new checks flag
- Test: `tools/tests/test_checks_map_links.py`

**Interfaces:**
- Consumes: `Repo`, `Rule`, `Finding`, `CHECKS`, `ENABLED` from Task 1.
- Produces:
  - `parse.expand_spec(spec: str, known: Sequence[str]) -> set[str]`: comma-separated items; `A to B` (same prefix and section, inclusive by number); `PREFIX-SECTION-*` and `PREFIX-*`; text in parentheses after an ID is a note and ignored. An item naming no known ID raises `ValueError` with the item.
  - `parse.enforcer_map(path: Path, text: str) -> list[tuple[int, str]]`: `(line, rules cell)` for each row of the first table under a heading containing "Rule-to-enforcer map"; empty when the file has no such heading.
  - Checks `enforcer-map` and `links`, both added to `ENABLED`.

- [ ] **Step 1: Write the failing tests**

```python
def test_expand_spec_ranges_wildcards_and_notes(self) -> None:
    known = ["GO-PRE-1", "GO-PRE-2", "GO-PRE-3", "GO-STY-1", "GO-STY-2", "CPP-SAF-3"]
    self.assertEqual(expand_spec("GO-PRE-1 to GO-PRE-3, GO-STY-*", known),
                     {"GO-PRE-1", "GO-PRE-2", "GO-PRE-3", "GO-STY-1", "GO-STY-2"})
    self.assertEqual(expand_spec("CPP-SAF-3 (`.at()` check)", known), {"CPP-SAF-3"})

def test_enforcer_map_reports_rule_missing_from_map(self) -> None:
    # file defines GO-TOOL-1 and GO-PRE-1; map lists only GO-PRE-1 -> finding names GO-TOOL-1
    ...
def test_enforcer_map_reports_unknown_id_in_map(self) -> None:
    # map lists GO-PRE-9, which no row defines -> finding at the map line
    ...
def test_links_reports_missing_file_and_missing_anchor(self) -> None:
    # [x](missing.md) and [y](other.md#no-such-heading) -> two findings; [z](https://example.com) none
    ...
def test_links_uses_github_heading_slugs(self) -> None:
    # heading "## 5. Adopting these guidelines in a project" -> anchor "#5-adopting-these-guidelines-in-a-project" resolves
    ...
```

The map check applies to files that have a rule-to-enforcer map table: every non-withdrawn rule of that file is covered by some row, and every ID in the map exists in that file. GitHub slug: lower-case, drop characters other than letters, digits, spaces, hyphens and underscores, spaces to hyphens.

- [ ] **Step 2: Run to verify they fail**: `python -m unittest tests.test_checks_map_links -v`. Expected: FAIL (`KeyError: 'enforcer-map'`).

- [ ] **Step 3: Implement** `expand_spec`, `enforcer_map`, the two checks; add them to `ENABLED`. Run Step 2 again. Expected: PASS.

- [ ] **Step 4: Run on this repository**: `python -m guidelines_check --check enforcer-map links`. Expected before fixing: findings (for example GO-TOOL-1 to GO-TOOL-3 and GO-TOOL-5 are in no Go map row).

- [ ] **Step 5: Fix each finding in the guideline files** by adding the missing IDs to the map row whose check enforces them, or correcting the link. Do not change any rule text. Run `python -m guidelines_check`. Expected: exit 0.

- [ ] **Step 6: Commit**: `git add tools guidelines README.md configs/README.md && git commit -m "Self-check: enforcer maps and links; complete existing maps"`

### Task 3: Gate-weakening detection and report

**Files:**
- Create: `tools/guidelines_check/weakening.py`, `tools/guidelines_check/gitref.py`
- Modify: `tools/guidelines_check/cli.py`
- Test: `tools/tests/test_weakening.py`

**Interfaces:**
- Consumes: `load_repo`, `Repo`, `Rule`, `Finding` from Task 1.
- Produces:
  - `gitref.load_repo_at(root: Path, ref: str) -> Repo`: reads the same file set at `ref` with `git show <ref>:<path>` (executable from `shutil.which("git")`, argument list, `check=True`, `timeout=30`). Raises `gitref.RefError(ref)` when the ref does not exist.
  - `gitref.default_base(root: Path) -> str`: the newest tag reachable from `HEAD` (`git describe --tags --abbrev=0`).
  - `weakening.Change` (frozen dataclass): `kind: Literal["deleted", "withdrawn", "enforcer-weakened", "obligation-weakened", "number-changed"]`, `rule_id: str`, `before: str`, `after: str`
  - `weakening.find_changes(base: Repo, head: Repo) -> list[Change]`
  - `weakening.check_release(changes: list[Change], base_version: str, head_version: str, changelog: str) -> list[Finding]`: every change of a kind other than `number-changed` needs the head MAJOR version to be greater than the base MAJOR version **and** the `## <head_version>` CHANGELOG section to name the rule ID; `number-changed` needs only the CHANGELOG mention.
  - `weakening.render_report(changes: list[Change], base_ref: str) -> str`: Markdown, heading `# Gate-weakening report`, one table row per change, or the line `No gate-weakening changes since <base_ref>.`
  - CLI subcommand: `python -m guidelines_check report [--base REF] [--summary PATH]` prints the report (and appends it to `PATH`, used for `$GITHUB_STEP_SUMMARY`), runs `check_release`, returns 1 on its findings, 2 when the base ref is missing.

Definitions for `find_changes` (per rule ID present in base):
- `deleted`: no row in head. `withdrawn`: head row has `withdrawn=True`, base row had not.
- `enforcer-weakened`: a mark among `[lint]`, `[ci]`, `[test]` in the base enforcer is absent from the head enforcer.
- `obligation-weakened`: the head text has fewer occurrences of the word "must" than the base text.
- `number-changed`: the multiset of numbers in the text differs, after removing version strings (`v?\d+\.\d+(\.\d+)?`), dates (`\d{4}-\d{2}-\d{2}`) and rule or rubric IDs.

- [ ] **Step 1: Write the failing tests**, each building a temporary git repository with `make_repo`, `git init`, one commit tagged `v0.3.0`, then edits:

```python
def test_deleted_rule_reported(self) -> None: ...           # kinds == ["deleted"]
def test_lint_to_review_reported(self) -> None: ...         # "[lint] errcheck" -> "[review]": ["enforcer-weakened"]
def test_must_to_should_reported(self) -> None: ...         # ["obligation-weakened"]
def test_threshold_change_reported(self) -> None: ...       # "at most 60 lines" -> "at most 80 lines": ["number-changed"]
def test_tool_version_bump_not_reported(self) -> None:
    # "v2.14.0 on 2026-10-09" -> "v2.15.0 on 2026-11-01" in a rule row
    self.assertEqual(find_changes(base, head), [])
def test_check_release_requires_major_and_changelog(self) -> None:
    # deleted GO-PRE-1, 0.3.0 -> 0.4.0 -> finding; 0.3.0 -> 1.0.0 with "GO-PRE-1" in "## 1.0.0" -> none
    ...
def test_report_missing_base_ref_exits_2(self) -> None:
    self.assertEqual(main(["--root", str(repo), "report", "--base", "v9.9.9"]), 2)
def test_report_lists_changes_and_writes_summary(self) -> None:
    # --summary file afterwards contains "# Gate-weakening report" and the rule ID
    ...
```

- [ ] **Step 2: Run to verify they fail**: `python -m unittest tests.test_weakening -v`. Expected: FAIL (`ModuleNotFoundError: No module named 'guidelines_check.weakening'`).

- [ ] **Step 3: Implement** `gitref.py`, `weakening.py` and the `report` subcommand. Run Step 2 again. Expected: PASS.

- [ ] **Step 4: Run on this repository**: `python -m guidelines_check report --base v0.3.0`. Expected: exit 0 and the Task 2 map fixes produce no change (map rows are not rule rows).

- [ ] **Step 5: Commit**: `git add tools && git commit -m "Self-check: gate-weakening report against a base ref"`

### Task 4: Content checks for decidable rules (implemented, enabled later)

**Files:**
- Modify: `tools/guidelines_check/checks.py`, `tools/guidelines_check/parse.py`
- Test: `tools/tests/test_checks_content.py`

**Interfaces:**
- Produces:
  - `parse.rubric_ids(common_text: str) -> set[str]`: IDs in the first cell of rows of the rubric tables in common §7 (`R-1`, `R-3a`, `R-D1`, `R-T1`).
  - Checks in `CHECKS` but **not** in `ENABLED` yet (Task 15 enables them): `lint-cited`, `review-rubric`, `obligation-words`, `should-conditions`. Constant `checks.PENDING = ("lint-cited", "review-rubric", "obligation-words", "should-conditions")`.

Check definitions:
- `lint-cited`: a rule whose enforcer contains `[lint]` and not the words "per language file" is cited by ID, or by a range or wildcard in the "Rules enforced" column of `configs/README.md`, or by ID in any file under `configs/`.
- `review-rubric`: a rule whose enforcer contains `[review]` names at least one rubric ID, and every rubric ID it names exists.
- `obligation-words`: rule text contains none of: "shall", "required to", "ought", "need to", "needs to", "have to", "has to", "mandatory", "recommended" (case-insensitive, whole words).
- `should-conditions`: a rule whose text contains the word "should" also contains "unless" or "except".

- [ ] **Step 1: Write the failing tests**: one passing and one failing fixture per check, plus `test_lint_cited_accepts_range_in_configs_readme` (`GO-PRE-1 to GO-PRE-5` in the README covers `GO-PRE-3`) and `test_review_rubric_rejects_unknown_question` (`[review] R-99`).
- [ ] **Step 2: Run to verify they fail**: `python -m unittest tests.test_checks_content -v`. Expected: FAIL (`KeyError`).
- [ ] **Step 3: Implement.** Run Step 2 again. Expected: PASS.
- [ ] **Step 4: Record the starting point**: `python -m guidelines_check --check lint-cited review-rubric obligation-words should-conditions`. Expected: exit 1 with findings in every file; Tasks 8 to 14 clear them file by file.
- [ ] **Step 5: Commit**: `git add tools && git commit -m "Self-check: decidable-rule checks (not yet enabled)"`

### Task 5: Gate wiring: lint the tool, hook, CI, README

**Files:**
- Create: `tools/requirements-dev.txt`, `.githooks/pre-commit`, `.github/workflows/self-check.yml`
- Modify: `README.md` (new section "Checking this repository"), `tools/pyproject.toml` (`[tool.ruff] extend = "../configs/python/ruff.toml"`, `[tool.mypy] strict = true`, `warn_unreachable = true`)

**Interfaces:**
- Consumes: `python -m guidelines_check` and its `report` subcommand.
- Produces: the commands the README documents and every later task runs:
  - `cd tools && python -m unittest discover -s tests && python -m guidelines_check && python -m guidelines_check report`

- [ ] **Step 1: Pin the lint tools** in `tools/requirements-dev.txt`: `ruff==0.16.10` and `mypy==2.4.0` with `--hash` lines for every file of each (and mypy's dependencies), generated with `pip download` and `pip hash`, so CI installs with `pip install --require-hashes -r tools/requirements-dev.txt` (PY-MOD-5).
- [ ] **Step 2: Lint the tool**: `ruff check --ignore-noqa tools && ruff format --check tools && mypy tools/guidelines_check tools/tests`. Expected: no findings; fix code, never configuration.
- [ ] **Step 3: Write `.githooks/pre-commit`** (Bash; follows the shell guidelines: `set -euo pipefail`, functions, `main "$@"`): runs the three commands of **Produces**. Make it executable (`git update-index --chmod=+x .githooks/pre-commit`). Install locally with `git config core.hooksPath .githooks`.
- [ ] **Step 4: Write `.github/workflows/self-check.yml`**: on `push` and `pull_request`; `actions/checkout` pinned by commit SHA with `fetch-depth: 0` (so tags exist for `report`); `actions/setup-python` pinned by commit SHA with Python `3.12` and `3.14` in a matrix (PY-TOOL-1); steps: install `requirements-dev.txt` with hashes, ruff, mypy, unit tests, `python -m guidelines_check`, `python -m guidelines_check report --summary "$GITHUB_STEP_SUMMARY"`. Look up the current release commit of each action on its releases page.
- [ ] **Step 5: Add the README section** "Checking this repository": the hook install command, the three commands, and one paragraph: in v0.4.0 the gate-weakening report does not block; the owner reads it in the CI job summary and the hook output (design §8.6).
- [ ] **Step 6: Verify**: run the three commands of **Produces**. Expected: unit tests pass, `guidelines_check` exit 0, report exit 0. Commit through the hook (no `--no-verify`).
- [ ] **Step 7: Commit**: `git add tools .githooks .github README.md && git commit -m "Run the self-check from a pre-commit hook and CI"`

### Task 6: Common guidelines: P-13, verifier wording, suppressions, GEN-14 to GEN-19

**Files:**
- Modify: `guidelines/common-coding-guidelines.md`, `README.md`, every `guidelines/*.md` header line, `guidelines/typescript-coding-guidelines.md` (TS-TOOL-3)

**Interfaces:**
- Produces: rule IDs `GEN-14` to `GEN-19` and principle `P-13`, used by Tasks 7 to 14.

- [ ] **Step 1: Objective and principle.** Add to common §1 under **Predictable** the bullet of design §6.1, and the row `P-13` with the text of design §6.1, linking to `data-safety-coding-guidelines.md` (created in Task 7).
- [ ] **Step 2: Roles.** Apply design §7.1a: README line 3 and the header of every guideline file read "Read by every implementer and verifier session, human or agent"; the secure file's "security reviewers" becomes "verifier sessions checking security"; common §3 defines `[review]` as "the verifier session answers the rubric question the rule cites (§7), in its report"; TS-TOOL-3 enforcer becomes `[review]` citing the GEN-19 rubric question (added in Task 8).
- [ ] **Step 3: Common §6** (design §6.6 and §8.6): entries may name `rule:` with a rule ID instead of `linter:`; the unused-entry check applies only to `linter:` entries; expiry at most 12 months, renewable; keep "Only the code owner adds an entry"; add that in v0.4.0 every added, extended or renewed entry appears in the gate-weakening report the owner reviews. Change the example `owner: architect` to a role-neutral value.
- [ ] **Step 4: GEN-14 to GEN-19** in common §4 with the wording of design §8.1 (GEN-19 as amended for detection only). Enforcers: GEN-14 `[lint] per language file; [ci] pattern scan`, GEN-15 `[lint] per language file`, GEN-16 `[ci] diff scan`, GEN-17 `[ci] per language file`, GEN-18 `[ci] dependency diff check`, GEN-19 `[ci] gate-weakening report`; each also cites its R-T question once Task 8 numbers them.
- [ ] **Step 5: Changing a guideline.** README "Changing a guideline" and common §8 gain design §8.5: a deleted, withdrawn or weakened rule needs a MAJOR version and a CHANGELOG entry naming it, and appears in the gate-weakening report.
- [ ] **Step 6: Verify**: `cd tools && python -m guidelines_check && python -m guidelines_check report --base v0.3.0`. Expected: exit 0 for both; the report lists no change (this task only adds rules and changes wording outside rule rows, except TS-TOOL-3, whose enforcer stays `[review]`).
- [ ] **Step 7: Commit**: `git commit -am "Common: P-13, verifier wording, rule-based suppressions, GEN-14 to GEN-19"`

### Task 7: Data-safety guidelines file

**Files:**
- Create: `guidelines/data-safety-coding-guidelines.md`
- Modify: `README.md` (index row, prefix `DATA-`), `guidelines/common-coding-guidelines.md` (P-13 link)

**Interfaces:**
- Consumes: P-13, GEN-17 from Task 6.
- Produces: rule IDs `DATA-1` to `DATA-11`, used by Tasks 8 to 14.

- [ ] **Step 1: Write the file** with the structure of the secure and observability files: title, one-line audience, version line `**Version:** 0.3.0` (bumped in Task 15), §1 why (design §1, two short paragraphs, no project names), §2 terms (design §6.3), §3 rules `DATA-1` to `DATA-11` (design §6.4, final wording; DATA-9 cites GEN-17; DATA-10 cites the process guidelines' critical area CA-6 by link), §4 "Per-language rules that implement these" (filled by Tasks 9 to 14), §5 rule-to-enforcer map.
- [ ] **Step 2: Verify**: `cd tools && python -m guidelines_check --file ../guidelines/data-safety-coding-guidelines.md`. Expected: exit 0.
- [ ] **Step 3: Commit**: `git add guidelines README.md && git commit -m "Add data-safety coding guidelines (DATA-1 to DATA-11)"`

### Task 8: Rubric with stable IDs; common file decidable

**Files:**
- Modify: `guidelines/common-coding-guidelines.md` §7 and §4
- Create: `docs/design/data-safety-and-gate-integrity-audit.md`

**Interfaces:**
- Produces: rubric IDs `R-1` to `R-11` (today's questions, same order and meaning), `R-D1` to `R-D11` (one per DATA rule), `R-T1` to `R-T6` (one per GEN-14 to GEN-19), and further `R-12` onward added by later tasks only when no existing question covers a rule. At most 25 top-level questions; sub-questions use letters (`R-3a`).
- Produces: the audit table file with columns `Rule | Old enforcer | New enforcer or rubric question | Reason`, and a section "Deferred to a MAJOR release".

- [ ] **Step 1: Rewrite §7 as three tables** (`| Id | Question | Rules |`): general (R-1 to R-11, with the verifier wording of design §7.3: answered for each changed file in the report, an unanswered question counts as "no"), destructive code R-D (applies to changes in units listed under DATA-10; `path:line` evidence for every "yes"), and test and gate integrity R-T (every change). Each question is answerable yes or no from the diff and the repository; split compound questions (today's question 11) into lettered sub-questions.
- [ ] **Step 2: Cite questions from rules**: every `[review]` enforcer in common, data-safety, secure and observability cites its question (`[review] R-4`). Write one audit-table row per changed enforcer.
- [ ] **Step 3: Common "should" and vague words**: give every "should" in common an `unless`/`except` condition; replace "small" in GEN-2's lead ("Functions must stay small:" is followed by numbers, so keep it only if the numbers define it).
- [ ] **Step 4: Verify**: `cd tools && python -m guidelines_check --check lint-cited review-rubric obligation-words should-conditions --file ../guidelines/common-coding-guidelines.md ../guidelines/data-safety-coding-guidelines.md` and `python -m guidelines_check report --base v0.3.0`. Expected: exit 0 for both (a `number-changed` entry is acceptable only with a CHANGELOG mention, added in Task 15; prefer no number change).
- [ ] **Step 5: Commit**: `git add guidelines docs && git commit -m "Rubric with stable IDs, R-D and R-T blocks; common rules cite questions"`

### Tasks 9 to 14: One language file each

Each of these tasks applies the same procedure to its files. They are independent of each other and may run in any order after Task 8.

| Task | Files | Language-specific content |
|---|---|---|
| 9 | `guidelines/go-coding-guidelines.md`, `configs/go/.golangci.yml`, `configs/go/.golangci.hot.yml` | GEN-14: forbidigo pattern for `(*testing.T).Skip`, `Skipf`, `SkipNow` with the GEN-11 exception documented; GEN-17: choose and pin a mutation tool (candidates Gremlins, go-mutesting); GEN-18: Go has no module age setting, so the rule names a `[ci]` check of the module proxy's `.info` timestamp; DATA-1: cite `nilerr`, `nilnil`, `errcheck` |
| 10 | `guidelines/cpp-coding-guidelines.md`, `configs/cpp/.clang-tidy`, `configs/cpp/hardening.cmake` | GEN-14: `GTEST_SKIP` and `DISABLED_` by `[ci]` pattern scan; GEN-17: mutation candidate Mull; GEN-18: new vcpkg port or baseline change is the dependency change; DATA-1: `bugprone-unused-return-value`, `[[nodiscard]]` |
| 11 | `guidelines/typescript-coding-guidelines.md`, `configs/typescript/eslint.config.js` | GEN-14 and GEN-15: the test-framework ESLint plugin rules for disabled tests and tests without `expect` (verify names and current versions); GEN-17: StrykerJS; GEN-18: the package manager's minimum release age setting (verify which managers support it and the key name); DATA-1: `no-empty` for catch, `no-floating-promises` |
| 12 | `guidelines/python-coding-guidelines.md`, `configs/python/ruff.toml`, `configs/python/mypy.ini` | GEN-14: pytest and unittest skip markers by `[ci]` pattern scan unless ruff has a rule; GEN-15: ruff `PT` rules where they apply; GEN-17: mutmut; GEN-18: the installer's newest-allowed-date setting (verify); DATA-1: ruff `BLE`, `S110`, `SIM105` |
| 13 | `guidelines/shell-coding-guidelines.md`, `configs/shell/.shellcheckrc` | New rule in §4 Safety (design §6.5): a script deletes only paths it created in the same run or package, and performs no inferred or policy deletion of user or recorded data; DATA-9 and GEN-17 do not apply (no mutation tool), stated in the file; SH-MOD-1 and SH-STY-2 "non-trivial" replaced by a closed definition |
| 14 | `guidelines/protobuf-coding-guidelines.md`, `guidelines/secure-coding-guidelines.md`, `guidelines/observability-coding-guidelines.md`, `configs/protobuf/buf.yaml` | Protobuf: decide whether a reply that drives a destructive operation needs a `PB-` row for an explicit result status (design §6.5) and add it if so; PB-PRE-3 and PB-PRE-10 moved to `[ci]` where a script can check them; OBS: add DATA rules to the per-language list line |

- [ ] **Step 1: Audit every `[review]` rule in the files** (design §7.2): move it to `[lint]`, `[ci]` or `[test]` when a tool or script can enforce it (change the baseline in `configs/` in the same task and cite the rule ID there), otherwise cite the rubric question that covers it, adding a question to common §7 only if none covers it. Write one audit-table row per rule in `docs/design/data-safety-and-gate-integrity-audit.md`. A rule that cannot pass either test without loosening is left unchanged and listed under "Deferred to a MAJOR release".
- [ ] **Step 2: Make every rule decidable** (design §8.2): every "should" gets an `unless`/`except` condition; replace vague words ("non-trivial", "small", "much smaller", "good", "where meaningful") with a number or a closed list, at least as strict as the most likely current reading.
- [ ] **Step 3: Add the new rows** from the table above for GEN-14, GEN-15, GEN-17, GEN-18 and DATA-1, numbered as the next free ID in the right section (tools rows in §1, error rows in predictability, test rows in testing), each verified against current documentation and cited with a link and "on 2026-11-01". Add every new or moved rule to the file's rule-to-enforcer map, and the DATA rows to the data-safety file's §4 list.
- [ ] **Step 4: Update `configs/README.md`** "Rules enforced" for every baseline file changed.
- [ ] **Step 5: Verify**: `cd tools && python -m unittest discover -s tests && python -m guidelines_check --check unique-ids enforcer-map links lint-cited review-rubric obligation-words should-conditions --file <each file of the task>` and `python -m guidelines_check report --base v0.3.0`. Expected: exit 0 for the checks; the report lists no `deleted`, `withdrawn`, `enforcer-weakened` or `obligation-weakened` entry for rules of these files.
- [ ] **Step 6: Commit**: `git add guidelines configs docs && git commit -m "<Language>: decidable rules, gate-integrity and data-safety rows"`

### Task 15: Release v0.4.0

**Files:**
- Modify: every `guidelines/*.md` version line, `README.md` (version, index already updated), `CHANGELOG.md`, `configs/README.md`, `tools/guidelines_check/checks.py`

**Interfaces:**
- Consumes: everything above.

- [ ] **Step 1: Enable all checks**: set `ENABLED` to every name in `CHECKS` and remove `PENDING`; update the unit test that asserts the default set.
- [ ] **Step 2: Versions**: `**Version:** 0.4.0 (2026-11-01)` in README and every guideline file.
- [ ] **Step 3: CHANGELOG** `## 0.4.0 (2026-11-01)`: P-13 and DATA-1 to DATA-11; GEN-14 to GEN-19; rubric IDs and the R-D and R-T blocks; `[review]` now means the verifier session; rule-based suppression entries; every enforcer moved by the audit (summarised by file, linking the audit table); new language rows by ID; baseline changes; the self-check, hook, CI job and the gate-weakening report (detection only; signed releases planned for v0.5.0); every rule ID whose numbers changed.
- [ ] **Step 4: Verify the whole gate**: `cd tools && python -m unittest discover -s tests && python -m guidelines_check && python -m guidelines_check report --base v0.3.0`. Expected: all exit 0; the report shows no `deleted`, `withdrawn`, `enforcer-weakened` or `obligation-weakened` entry, and every `number-changed` rule is named in the 0.4.0 CHANGELOG section.
- [ ] **Step 5: Search for forbidden content**: `git grep -n -i -E "claude|co-authored-by|generated (by|with)" -- . ':!docs/design'` returns nothing, and no project, product or customer name appears in `guidelines/`, `configs/`, `README.md` or `CHANGELOG.md`.
- [ ] **Step 6: Commit**: `git commit -am "Release v0.4.0"`. Tagging and pushing are left to the owner.
