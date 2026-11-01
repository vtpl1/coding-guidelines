# Design: data safety, verifiable rules and gate integrity (v0.4.0)

Design document, 2026-10-31. Items marked **[call]** are the designer's defaults, not the owner's decisions; they are open to change.

This is the first of three pieces of work agreed with the owner on 2026-10-31, in this order:

1. **This document**: a data-safety principle and rules for every language, making every rule checkable by a verifier session, and rules that keep a change from weakening the gate it must pass (added after an audit of the guidelines for AI-only development, 2026-11-01).
2. Rust language guidelines and baseline configurations (separate design).
3. Adopting the guidelines in an existing codebase with many findings (separate design).

## 1. Intent and why

All code in the organisation is written, verified and merged by AI agent sessions: one session implements from a brief, a different session verifies, and an agent merges (owner, 2026-10-31). The guidelines must **allow AI-only development**: no rule may depend on a human reading code. The owner checks and reviews the **final developed product**, its behaviour, evidence and telemetry, not its code (owner, 2026-11-01). The owner's worst outcome is **silent data loss or wrongful deletion** at a customer site.

The guidelines are therefore the only check between a brief and production. Three consequences:

- Destructive operations need rules of their own, because today no rule names them. The closest are P-4 (errors are values) and SEC-9 (fail closed), and neither says what a syncer may delete after a failed read.
- A rule only protects anything if a tool fails the gate on it, a test proves it, or the verifier session can answer it yes or no from the diff and the repository. A rule that needs human judgement is, in practice, not checked.
- The gate itself must be protected. An agent asked to make a red gate green can skip a test, loosen an assertion, add a suppression or pull in a package it half-remembers, and today no rule forbids any of these. The guidelines repository also has no checks of its own, although its changes are also written by agents.

### 1.1 The code this must serve

The rules must fit every kind of code the organisation writes that destroys data, in Go, C++, Python, shell and, later, Rust:

| Kind of code | Destructive operations |
|---|---|
| Database syncers and replicators | mirrored deletes and drops on a standby, conflict resolution, making a target identical to a source |
| Site agents and updaters | pruning old releases, rollback, swapping their own binary |
| Recorders and media stores | retention that deletes the oldest segments (file, then index row) below a free-space mark, pruning empty directories, truncating a reused file |
| Data bridges and pipelines | moving records between stores |
| Services bound to a legacy service's exact output | any of the above, where the observable behaviour may not change |

Two patterns set the bar:

- A syncer should delete on a standby only after a successful, complete read of the active side, with a per-cycle cap that alerts and skips. The guidelines should make that the rule everywhere.
- A retention runner may keep evicting for a fixed number of consecutive failed disk probes, using the last good free-space reading, so a disk-saturation storm still drains. That is a deliberate, bounded, documented decision to act on stale input. The rules must allow it when it is stated and bounded, and must not force a recorder to stop freeing space.

## 2. Goals

1. A new principle in the common guidelines: data is never lost silently, and never deleted because a read failed.
2. Rules that turn the principle into checks every language can apply, with an enforcer for each.
3. Every existing rule marked **[review]** is either moved to [lint] or [test], or rewritten as a yes/no question in the review rubric that a verifier session can answer from the diff and the repository.
4. A verifier checklist for code that destroys data, stricter than the general rubric.
5. No change can pass the gate by weakening it: disabled tests, weakened assertions, tests that cannot fail, and self-approved suppressions are all caught (§8).
6. A new dependency is checked to exist, to be established, and to have a stated reason (§8).
7. Every rule is decidable: each "should" states when the exception applies, and vague words become numbers or lists (§8).
8. This repository checks itself on every commit (§8).

## 3. Non-goals

- Rust rules (piece 2) and the adoption path for codebases with many findings (piece 3).
- Process rules: who merges, holdout tests, the critical-area list (CA-1 to CA-11), coverage and mutation-score floors, model-family requirements. These live in [vtpl1/software-development-guidelines](https://github.com/vtpl1/software-development-guidelines) (`process/review-and-verification.md`, `process/testing-and-quality-gates.md`), and coding-standards.md §1 says the coding guidelines do not restate process. This design links to them and adds only code-level rules.
- Backup, disaster recovery and database operations. The rules govern code that deletes or overwrites, not how operators keep copies.

## 4. Anti-goals (failure even if the rules are written)

- A rule a verifier session cannot decide from the diff and the repository.
- A rule that stops intended deletion: a recorder that cannot free disk space loses all new recordings, which is worse than losing the oldest by policy.
- A rule that forces a change in observable behaviour in a service bound to a legacy service's exact output. Such code must be able to take a suppression entry (common §6) instead.
- Restating a process rule from the software-development-guidelines repository.
- Rules so general ("be careful when deleting") that every change passes them.
- A ban on skipping tests that breaks legitimate platform exceptions (GEN-11): a test that cannot run on a platform must still be expressible, with a recorded reason.
- A dependency rule so strict that a security fix in a new release cannot be taken the day it ships.

## 5. Constraints

- Repository conventions (README, common §3, §8): rule tables with an ID, the principle it serves and an enforcer; RFC 2119 words only; each rule cites the primary source it rests on where one exists; a new or stricter rule is a MINOR version, so this ships as **v0.4.0** with a CHANGELOG entry.
- Rules are language-neutral here. Per-language enforcement (which linter rule, which mutation tool) goes into each language file in the same release where a tool exists; otherwise the enforcer is [test] or [review].
- Only one agent model family is approved, so "an independent verifier" means a fresh session with no access to the implementer's conversation, not a different model.
- No AI attribution in files or commits (owner, 2026-10-31).

## 6. Part 1: data safety

### 6.1 Principle P-13 (common §2)

**P-13 Data is never lost silently.** An operation that deletes, overwrites, truncates, drops, prunes or evicts data acts only on a stated rule or on complete, verified evidence, never on the absence of data in a read that failed, timed out or was cut short. Every such operation is bounded, ordered so a crash leaves the data recoverable, visible to an operator, and proven by tests that inject the failures. Serves: predictable.

The objective (common §1) gains one bullet under **predictable**: "data is destroyed only by a stated rule or on verified evidence, within a stated bound, and every destruction is counted".

### 6.2 Where the rules live [call]

A new file `guidelines/data-safety-coding-guidelines.md` with prefix `DATA-`, linked from P-13, in the same way P-9 links to the secure guidelines and P-11 to the observability guidelines. The owner asked for the rules "in the common guidelines"; a separate cross-language file, like `SEC-` and `OBS-`, keeps the common file short and matches how the repository already handles cross-cutting topics. The README index, common §2 and every language file's enforcer map are updated to reference it.

### 6.3 Terms

- **Destructive operation**: deletes, overwrites, truncates, drops, prunes, evicts or compacts away data that is not reproducible from another source the code can name. Rewriting a cache or regenerating derived data is not destructive.
- **Policy deletion**: destroys data because a stated rule says so: age, quota, count, free-space level, retention period. The loss is intended. Examples: retention of recordings, release pruning, clip cleaning.
- **Inferred deletion**: destroys data because another source seems not to have it, or seems to have a newer version. Examples: mirroring a delete to a standby, reconciling a target to a source, removing "orphaned" files or rows, rollback that discards a newer state.
- **Authority**: the source an inferred deletion follows.

### 6.4 Rules (draft; the builder writes the final wording)

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| DATA-1 | A read whose result can lead to a destructive operation must return a result that tells apart *complete*, *empty*, *partial* and *failed*. A failed, timed-out or partial read must never be turned into empty, zero or a default value | P-13, P-4 | [lint] per language file (error-swallowing checks); [review] rubric |
| DATA-2 | An inferred deletion must follow only a complete, successful read of the authority in the same cycle (every page read to its end, no error, no timeout), or an explicit record of the deletion (a tombstone or delete log). Absence from a read is never evidence by itself | P-13 | [test] DATA-8; [review] |
| DATA-3 | A policy deletion must name its rule (age, quota, count, threshold) in configuration or the design, and select only what that rule selects, oldest or lowest-priority first. It may act on stale input (a last good reading) only within a stated bound of time or attempts, with the reason written beside the code | P-13, P-2 | [review] |
| DATA-4 | Each destructive step must have a per-cycle bound (count, fraction or bytes). Inferred deletion that would exceed it must stop, raise an alert and wait for confirmation (a later verified cycle or an operator). For a policy deletion the policy is the bound, and exceeding the expected rate raises an alert without stopping | P-13, P-2 | [test]; [review] |
| DATA-5 | Data that cannot be rebuilt from another named source should be moved aside (quarantine, conflicts store, trash with its own retention) before it is removed. Immediate irreversible removal of such data must be stated in the design | P-13 | [review] |
| DATA-6 | A destructive operation of more than one step must be ordered so that a crash between any two steps leaves the data recoverable, or leaves only a harmless leftover a later pass removes. The order and the reason are stated beside the code. A replacement is written in full and made durable before the old copy is removed (write, flush, sync, rename, sync the directory) | P-13, P-1 | [review]; [test] crash-point tests where the store allows |
| DATA-7 | Every destructive operation must be counted by kind, reason and outcome (done, skipped, refused at the bound), and each bound hit raises an alert. Logging is per batch or per state change, never per item (OBS-18) | P-13, P-11 | [review]; [test] OBS-17 |
| DATA-8 | Every destructive path must have tests that inject each failure of its inputs and steps: the read fails, times out, returns empty, returns partial, and the process stops between steps. Each test asserts that nothing beyond the policy was destroyed. Stores are replaced by fakes that can produce each failure (P-5) | P-13, P-5 | [test] |
| DATA-9 | The tests of a destructive path must fail when its code is changed (the destructive-code case of GEN-17, §8.1): CI runs mutation testing on the units listed under DATA-10 with the tool named in each language file and reports surviving mutants. Each surviving mutant on a changed line is either killed by a new test or recorded as equivalent with a one-line reason; the verifier checks this (R-D). Score floors are not set here; they belong to the process guidelines (testing-and-quality-gates §4) **[call]** | P-13 | [ci] per language file; [review] R-D |
| DATA-10 | Code that performs destructive operations must sit in units named for that purpose, listed in the "Critical paths" table of the project profile (process guidelines, coding-standards §3) against critical area CA-6 "Data deletion and migration" (review-and-verification §2.1), so the verifier applies the checklist of §7.3. A change that adds a destructive operation outside a listed unit is a finding | P-13, P-6 | [review] R-D |
| DATA-11 | A unit that both reads an authority and destroys data must state its failure direction: *keep data* (the default: on doubt, do nothing and alert) or *free space* (only for a policy deletion, within DATA-3 and DATA-4) | P-13, SEC-9 | [review] |

Rule ideas the builder may merge, split or renumber; the content of each must survive.

### 6.5 Per-language enforcement in this release

Each language file gains rows that implement DATA-1 and DATA-9 with the tools it already uses, and a line in its enforcer map. Starting points the builder verifies against current tool documentation before citing:

- **Go**: `nilerr`, `errcheck`, `nilnil` already cover part of DATA-1. Mutation tool to be chosen and pinned (candidates: Gremlins, go-mutesting).
- **C++**: `bugprone-unused-return-value`, `[[nodiscard]]`; mutation candidate Mull.
- **TypeScript**: `no-empty` for catch blocks, `@typescript-eslint/no-floating-promises`; mutation candidate StrykerJS.
- **Python**: ruff `BLE`, `S110` (try-except-pass), `SIM105`; mutation candidate mutmut.
- **Shell**: `set -euo pipefail` (existing SH rules). No mutation tool exists, so shell gets a new rule instead of DATA-9 **[call]**: a shell script may delete only paths it created itself in the same run or package (temporary files, its own package files), and must not perform an inferred deletion or a policy deletion of user or recorded data; such code is written in Go or Python. This keeps package maintainer scripts and git hook wrappers valid.
- **Protobuf**: no rule; DATA-1's result distinction appears in contracts as explicit status fields where a reply drives a destructive operation (builder decides whether this needs a `PB-` row).
- **Rust**: deferred to piece 2.

### 6.6 Exceptions for rules no linter checks [call]

Common §6 today assumes a linter rule: each entry names a `linter:` and CI fails on an unused entry. It is extended so an entry may instead name `rule:` with any rule ID (for example `DATA-6`), for rules enforced by [review] or [test]. For such entries the unused-entry check does not apply; the verifier checks that the code at `path` still needs the entry (R-D). Every entry keeps an owner, a reason that cites a tracked ID, and an expiry of at most 12 months, renewable by the owner. A service bound to a legacy service's exact output cites that compatibility requirement as the reason and renews yearly. This adds a way to record an exception without removing any requirement, so it is not a loosening under common §8.

## 7. Part 2: rules a verifier session can check

### 7.1 Meaning of [review]

Common §3 is changed so that **[review]** means "the verifier session answers the named rubric question for the change", not "a reviewer checks it". The verifier is a fresh session with no access to the implementer's conversation (process guidelines, review-and-verification §4). A human may also read; the rules no longer depend on it.

### 7.1a No rule depends on a human reading code

An audit of every file on 2026-11-01 found these places that assume a human reviewer or approver. Each is reworded so an agent session can fulfil it:

| Where | Today | Change |
|---|---|---|
| README line 3 and the header of every guideline file | "Read by every author and reviewer" ("by security reviewers" in the secure file) | "Read by every implementer and verifier session, human or agent" |
| Common §3 | [review] = "the reviewer checks it with the rubric" | as §7.1 |
| Common §6 | "Only the code owner adds an entry; an author never adds one to get green"; example `owner: architect` | as GEN-19 (§8.1): the owner approves each entry, recorded where an agent cannot write it (§8.6); the `owner` field names the role accountable for removing the entry, with a neutral example |
| Common §7 | "For each changed file the reviewer answers" | "For each changed file the verifier session answers, in its report" |
| TS-TOOL-3 | "a reviewed configuration change" | a baseline change under GEN-19: owner approval (§8.6) |
| Common §5 and the README "Changing a guideline" | changes by pull request, no approver named | see §8.5 |

"Owner", "reader" and "operator" in the rules about resources, code readability and telemetry are not people approving code and stay as they are. "Operator" is the person running the product, which is how the owner checks it (§8.7).

### 7.2 Audit of existing [review] rules

Every rule across all files whose enforcer is [review] is checked:

1. If a linter, a CI script or a test can enforce it, the enforcer changes, and the baseline configuration changes in the same release.
2. Otherwise the rule is covered by a rubric question that can be answered yes or no from the diff and the repository, and the rule's enforcer cites it ("[review] R-4").
3. A rule that fails both tests is reworded so it passes one, without loosening it. If that cannot be done without loosening or withdrawing the rule, it stays as it is in this release and is listed for a later MAJOR release **[call]**. This release only adds, tightens or reclassifies, so it stays v0.4.0 and projects pinned at an earlier 0.x version upgrade as a MINOR change.

There are about 100 such rules today (Go 30, shell 15, protobuf 13, observability 12, the rest 5 to 8 each). The builder produces the audit as a table in the pull request description: rule ID, old enforcer, new enforcer or rubric question, reason, and the list deferred to a MAJOR release.

### 7.3 Rubric (common §7)

- Questions get stable IDs so rules and verifier findings can cite them. Today's questions 1 to 11 become R-1 to R-11 in the same order and meaning, so existing citations stay valid; new questions are appended **[call]**.
- The rubric stays short enough to answer in full: about 15 to 25 top-level questions, one per principle or topic, with lettered sub-questions (R-3a, R-3b) where several rules need separate yes/no answers. Not every rule needs its own question; a rule cites the question that covers it **[call]**.
- Each question is phrased so that "no" names a defect and the evidence is in the diff or the repository (for example "Does every new goroutine appear in a join?" rather than "Is concurrency handled well?").
- A new block, **R-D (destructive code)**, applied to any change in a unit listed under DATA-10, with one question per DATA rule. Example: "For each delete in this change, which read authorises it, and is there a test where that read fails and nothing is deleted?"
- The verifier answers every applicable question in its report, with `path:line` evidence for each "yes" on R-D questions. An unanswered question counts as "no".

## 8. Part 3: gate integrity

### 8.1 Rules (draft; the builder writes the final wording and IDs)

New general rules in common §4, numbered after GEN-13 **[call]**:

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| GEN-14 | A test must not be disabled, skipped or excluded from the run (`t.Skip`, `@pytest.mark.skip`, `it.skip`, `xit`, `GTEST_SKIP`, `DISABLED_` prefixes, `#[ignore]`, build tags or filters that drop tests) except for a platform the test cannot run on (GEN-11), with a condition in code and a reason that cites a tracked ID. A skip without both fails the gate | P-10 | [lint] per language file where a rule exists, else [ci] a pattern scan |
| GEN-15 | Every test must assert something its unit controls: a test with no assertion, or whose only assertion is that no error or panic occurred when the function cannot fail, is a defect | P-5 | [lint] per language file where a rule exists (for example `expect-expect` in the TypeScript test plugins); [review] R-T |
| GEN-16 | A change must not remove an assertion, widen a tolerance, change an expected value, or regenerate a golden file, unless its brief names the behaviour change that requires it. The verifier lists every such edit in its report with the brief item that allows it | P-5 | [review] R-T; [ci] a diff scan that lists changed assertion lines for the verifier |
| GEN-17 | The tests of every unit listed under critical paths in the project profile must fail when its code is changed: CI runs mutation testing on those units with the tool named in each language file, and each surviving mutant on a changed line is killed by a new test or recorded as equivalent with a one-line reason. Score floors stay in the process guidelines. DATA-9 becomes the destructive-code case of this rule | P-5 | [ci] per language file; [review] R-T |
| GEN-18 | A new direct dependency must: exist on its official registry under the exact name used; have been published at least 30 days before it is added, unless the change is a security fix that names the advisory **[call]**; carry a licence on the project's allow list; and have a one-line reason in the change that says why the standard library or an existing dependency does not serve. Each language file names the tool or setting that enforces the age floor where one exists | P-7 | [ci] dependency diff check; [review] R-T |
| GEN-19 | No agent session may add, extend or renew an entry in `lint-suppressions.yaml`, loosen a baseline configuration, or add to a test-exclusion list on its own. Each such change needs the owner's approval of a one-paragraph summary (rule, scope, reason, expiry). In v0.4.0 the gate detects and reports every such change for the owner (§8.6); it does not block | P-10 | [ci] gate-weakening report (§8.6); [review] R-T |

GEN-19 keeps the human decision common §6 already had ("only the code owner adds an entry") and adds a report that makes every such change visible, so it is not a loosening.

### 8.2 Every rule decidable

- Each of the 13 rules that use **should** gains the condition under which it may be skipped, written so the verifier can check it (for example PY-STY-4: "unless the type must be mutable or hold a field that is not hashable").
- Vague words get a number or a closed list. Known cases: "non-trivial" (SH-MOD-1, SH-STY-2), "much smaller dependency set" (GO-MOD-13), "small" (CPP-MOD-3, GO-MOD-5). The builder searches every file for the rest.
- Each rewording must keep the rule at least as strict as its most likely current reading; where that is not possible the rule is listed for the later MAJOR release (§7.2).

### 8.3 Rubric block R-T (test and gate integrity)

Applied to every change, one question per rule of §8.1. Examples: "Does this change skip, disable or filter out any test? If yes, does each skip have a platform condition and a tracked ID?"; "Does this change edit an existing assertion or expected value? If yes, which brief item requires it?"; "Does this change add a dependency? If yes, where is its reason, and does the dependency check pass?"

### 8.4 This repository checks itself [call]

A script in this repository (Python standard library only, so it needs no install; the PY rules apply to it) runs from a pre-commit hook and a GitHub Actions workflow. It fails when:

- a rule ID appears twice, or a withdrawn ID is reused (common §8);
- a rule in a language file is missing from that file's rule-to-enforcer map, or the map names a rule that does not exist;
- a rule marked [lint] is cited in no baseline file under `configs/`, or a baseline file cites a rule that does not exist;
- a rule marked [review] cites no rubric question, or cites one that does not exist;
- a relative link does not resolve;
- the version line of a guideline file differs from the README version, or the CHANGELOG has no entry for it;
- a rule row uses an obligation word other than must, must not, should, should not or may (common §3), or a "should" row states no condition (§8.2).

### 8.5 Changes to the guidelines themselves

With agents also editing this repository, a change that loosens or withdraws a rule is the cheapest way to make every project's gate green. The self-check of §8.4 therefore also fails when a rule row is deleted, a [lint] enforcer becomes [review], a number in a rule gets looser, or a "must" becomes "should", unless the change bumps the MAJOR version and its CHANGELOG entry names the rule. Such a change also needs the owner's approval; in v0.4.0 it appears in the gate-weakening report (§8.6).

### 8.6 The few human checkpoints (owner, 2026-11-01)

The owner decided that very few human checkpoints remain. Everything else is done by agent sessions. The owner approves only changes that weaken a gate, and approves them from a summary, without reading code:

| Checkpoint | What the owner approves | Rule |
|---|---|---|
| A project suppression entry, a loosened baseline setting, or a test exclusion | a one-paragraph summary: rule, scope, reason, expiry | GEN-19 |
| A loosened or withdrawn rule in this repository (a MAJOR version) | the CHANGELOG entry naming the rule and the reason | §8.5 |

**v0.4.0: detection only (owner, 2026-11-01).** Agent sessions use the owner's own repository-host account, and the host plan offers no branch protection for private repositories, so no approval can yet be recorded outside an agent's reach. In v0.4.0 the gate therefore does not block: it produces a **gate-weakening report** listing every change that would need the owner's approval (each rule deleted, withdrawn or weakened in this repository, and in projects every suppression entry, loosened baseline setting or test exclusion). The report is printed by the local hook and written to the CI job summary, and the owner reviews it with the final product.

**From v0.5.0: signed releases (owner, 2026-11-01).** The owner will sign releases with a hardware security key, so an approval becomes a signature only the owner can make. That is a separate design.

### 8.7 What the owner checks in the final product

The owner reviews behaviour, not code, so the product must make its behaviour checkable. The guidelines already require most of what the owner looks at: telemetry of every bound, lifetime and failure class (P-11, OBS-8, OBS-9), build information at start (OBS-15), liveness and readiness (OBS-14), and counts of every destructive operation (DATA-7). No new rule is added here **[call]**; the process guidelines decide what evidence a release carries.

## 9. Deliverables

- `guidelines/common-coding-guidelines.md`: objective bullet, P-13, §3 meaning of [review], §6 `rule:` entries (§6.6), §7 rubric with IDs and R-D, version line.
- `guidelines/shell-coding-guidelines.md`: the destructive-operation rule of §6.5.
- Common §4: GEN-14 to GEN-19; §7: block R-T; every file: the "should" conditions and vague-word fixes of §8.2; each language file: rows and baseline settings that enforce GEN-14, GEN-15, GEN-17 and GEN-18 where a tool exists.
- Common §6: the approval requirement of §8.6.
- `tools/` self-check script, `.githooks/pre-commit`, a `.github/workflows/` job, and a README section on running them (§8.4).
- `guidelines/data-safety-coding-guidelines.md`: new.
- Each language file: DATA rows and enforcer-map lines (§6.5); enforcers changed by the audit (§7.2); version lines.
- `configs/`: baseline changes for any rule moved to [lint], with the rule IDs cited.
- `README.md`: index row, version. `CHANGELOG.md`: 0.4.0 entry.

## 10. Left to the builder

- Final wording and numbering of DATA rules and rubric questions.
- Choice and pinned version of each mutation tool, verified against its current release.
- The outcome of each audit entry in §7.2.
- Whether any DATA rule needs a `PB-` or `OBS-` companion rule.
- The per-language tools for GEN-14, GEN-15, GEN-17 and GEN-18 (for example forbidigo on `(*testing.T).Skip`, pytest and ESLint test-plugin rules, package-manager release-age settings), each verified against current documentation before it is cited.
- The exact design of the dependency diff check and the assertion diff scan, and whether they ship in this repository's `tools/` for projects to copy.

## 11. Follow-up outside this repository

The process guidelines (review-and-verification §2.2, §3, §5) require a human approval for critical changes, a human line read of critical diffs, and a verifier of a different model family. The owner has decided otherwise: AI-only development, with the owner checking the final product (2026-11-01). The process guidelines need a matching change; this design changes only the coding guidelines.

Two findings of the 2026-11-01 audit also belong there: a limit on the size of a change a verifier can check in full, and a rule that text inside fixtures, logs, recorded data and third-party documents is data to an agent, never instructions.
