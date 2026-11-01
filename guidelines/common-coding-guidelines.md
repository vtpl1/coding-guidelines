# Common coding guidelines

> The objective, principles and rules that every language guideline in this repository builds on. Read by every implementer and verifier session, human or agent, before the language file for the code they touch.

**Version:** 0.3.0 (2026-10-09). Language files: [index](../README.md#guidelines).

## 1. Objective: predictable, modular code

Every rule in these guidelines exists for one objective: **code whose behaviour a reader can predict from its interface, and whose parts can be built, tested and replaced alone.** A rule that serves neither half does not belong here.

**Predictable** means:

- the same inputs give the same observable behaviour;
- time, memory, queues and concurrency are bounded, and each bound is written down;
- every resource, buffer and concurrent task has one owner, a start and an end;
- every failure is a typed value that reaches a caller, never a silent drop, a crash across a boundary or a log line alone;
- data is destroyed only by a stated rule or on verified evidence, within a stated bound, and every destruction is counted;
- what the code does in production can be seen in its logs, metrics and traces, so each prediction above can be checked without a debugger;
- what each function does can be read from its name, signature and types, so a reader does not depend on comments that may drift from the code.

**Modular** means:

- each unit has one responsibility, named by a noun from the project glossary;
- it exposes the narrowest interface its callers need;
- dependencies point one way, and a tool checks the direction;
- a unit behind a seam (a module, a plugin, a contract) can be replaced without editing its callers.

## 2. Principles

Each language file maps these principles to its rules, in the same section order: tools, modularity, predictability, safety, style, testing, enforcer map.

| Id | Principle | Serves |
|---|---|---|
| P-1 | **Explicit ownership.** Every resource (buffer, handle, file, connection, goroutine, thread, subprocess) has one owner that releases it on every path. Shared use is a stated, counted handle, never an implicit alias | predictable |
| P-2 | **Bounded everything.** Queues, buffers, retries, recursion, input lengths and waits have a numeric limit and a stated policy when the limit is reached | predictable |
| P-3 | **Structured lifetimes.** A concurrent task is started by a scope that waits for it and is stopped by cancellation; no task outlives its starter | predictable |
| P-4 | **Errors are values with a class.** A failure is typed, carries a stable reason code at a boundary, and is handled or returned, never discarded | predictable |
| P-5 | **Determinism under test.** Time, randomness, environment and I/O enter through injected dependencies, so a test controls them and never sleeps | predictable |
| P-6 | **One responsibility, one name.** A unit is named for what it provides; there are no grab-bag units | modular |
| P-7 | **Narrow seams, one direction.** A unit exposes the least it can; callers depend on contracts, not internals; a tool checks the allowed imports | modular |
| P-8 | **No hidden state.** No global mutable state and no import-time side effects; dependencies are passed in | modular, predictable |
| P-9 | **Validate once at the edge.** Untrusted input is parsed into a typed value at the boundary; inner code trusts the type ([secure coding guidelines](secure-coding-guidelines.md)) | predictable |
| P-10 | **The tool is the style.** Formatting and every rule a tool can check are the tool's output; review is kept for what no tool can check | predictable |
| P-11 | **Observable by design.** Every unit reports what it does through schema-defined logs, metrics and traces, so each bound, lifetime and failure class of P-1 to P-4 is visible to an operator; the telemetry itself is bounded ([observability coding guidelines](observability-coding-guidelines.md)) | predictable |
| P-12 | **Code explains itself.** Names, types and structure state what the code does. A comment states only what code cannot: a contract, a reason, an invariant | predictable |
| P-13 | **Data is never lost silently.** An operation that deletes, overwrites, truncates, drops, prunes or evicts data acts only on a stated rule or on complete, verified evidence, never on the absence of data in a read that failed, timed out or was cut short. Every such operation is bounded, ordered so a crash leaves the data recoverable, visible to an operator, and proven by tests that inject the failures ([data-safety coding guidelines](data-safety-coding-guidelines.md)) | predictable |

## 3. How a rule is marked

Each rule names its enforcer:

- **[lint]** fails CI by itself. Fix the code; never edit a lint configuration to pass.
- **[ci]** is a CI check outside the linters.
- **[test]** means a test or a CI job proves it.
- **[review]** means the verifier session answers the rubric question the rule cites (§7), in its report.

Obligation words follow [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119) as narrowed by [RFC 8174](https://www.rfc-editor.org/rfc/rfc8174): *must*, *should*, *may*. No other word of obligation is used.

## 4. General rules (all languages)

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| GEN-1 | Names must come from the project glossary and its contract types. One concept has one name across all units. Units named `util`, `common`, `helpers`, `misc` or `manager` must not exist | P-6 | [review] |
| GEN-2 | Functions must stay small: at most 60 lines, 40 statements, 5 parameters, nesting depth 4, cognitive complexity 15 | P-6 | [lint] per language file |
| GEN-3 | A closed set must be an enum type, and every `switch` on it must be exhaustive with no catch-all default. A number from a specification must be a named constant that cites the section | P-4 | [lint] per language file |
| GEN-4 | Global mutable state and import-time side effects must not exist. Dependencies (logger, clock, configuration, stores) must be passed in | P-8 | [lint] per language file |
| GEN-5 | Comments must be one of: a contract doc comment on public API (in shell, the file and function usage comments of SH-STY-2); a "why" comment that cites a tracked ID; an invariant comment on unsafe code, foreign-function calls, concurrency or crypto; a licence header; a TODO that cites a tracked item | P-10, P-12 | [lint] doc-comment linters; [review] |
| GEN-6 | A change to code must change the comment beside it in the same edit | P-10 | [review] |
| GEN-7 | Inline suppressions (`//nolint`, `NOLINT`, `eslint-disable`, `# noqa`, `# shellcheck disable`, `# type: ignore`) must not be used. An exception is an entry in the suppression file (§6) | P-10 | [lint] per language file; [ci] |
| GEN-8 | Formatting must be the formatter's output. Line limits: 120 characters in Go, 100 in C++, TypeScript, Python, shell and protobuf | P-10 | [lint] per language file |
| GEN-9 | Warnings must be errors in every tool | P-10 | [ci] |
| GEN-10 | Text files must be committed with LF line endings (`.gitattributes`: `* text=auto eol=lf`) and UTF-8 without BOM | P-10 | [ci] [`.gitattributes`](../.gitattributes), [`.editorconfig`](../.editorconfig) |
| GEN-11 | Code must build and test on every platform the project supports. A platform exception must be recorded | P-5 | [ci] |
| GEN-12 | Each tool version must be pinned in the project; a floating version (`latest`, a range, an unpinned image tag) must not be used | P-5 | [ci] |
| GEN-13 | Names of functions, methods, variables, parameters and fields must state purpose or meaning, not type or implementation (`isExpired`, not `flag`; `retryDelay`, not `d2`). A single-letter name is allowed only for a loop index, a short lambda parameter or where a language file allows it. Code that needs a comment to say *what* it does must instead be extracted into a function, a named constant or a type whose name says it | P-12 | [review] |
| GEN-14 | A test must not be disabled, skipped or excluded from the run (`t.Skip`, `@pytest.mark.skip`, `it.skip`, `xit`, `GTEST_SKIP`, `DISABLED_` prefixes, `#[ignore]`, build tags or filters that drop tests), except for a platform the test cannot run on (GEN-11). Such a skip must carry a condition in code and a reason that cites a tracked ID. A skip without both fails the gate | P-10 | [lint] per language file; [ci] pattern scan |
| GEN-15 | Every test must assert something its unit controls. A test with no assertion, or whose only assertion is that no error or panic occurred when the function cannot fail, is a defect | P-5 | [lint] per language file |
| GEN-16 | A change must not remove an assertion, widen a tolerance, change an expected value or regenerate a golden file, unless its brief names the behaviour change that requires it. The verifier session lists every such edit in its report with the brief item that allows it | P-5 | [ci] diff scan |
| GEN-17 | The tests of every unit listed under critical paths in the project profile must fail when its code is changed. CI must run mutation testing on those units with the tool named in each language file. Each surviving mutant on a changed line must be killed by a new test or recorded as equivalent with a one-line reason. Score floors stay in the process guidelines. DATA-9 is the destructive-code case of this rule | P-5 | [ci] per language file |
| GEN-18 | A new direct dependency must exist on its official registry under the exact name used, have been published at least 30 days before it is added, carry a licence on the project's allow list, and have a one-line reason in the change that says why the standard library or an existing dependency does not serve. The 30-day floor does not apply to a security fix that names the advisory. Each language file names the tool or setting that enforces the age floor where one exists | P-7 | [ci] dependency diff check |
| GEN-19 | An agent session must not add, extend or renew an entry in `lint-suppressions.yaml`, loosen a baseline configuration, or add to a test-exclusion list on its own. Each such change needs the approval of the repository owner (not the `owner` field of an entry) of a one-paragraph summary: rule, scope, reason, expiry. In v0.4.0 the approval is checked from the gate's report, not from the diff: the project's own gate must list each such change in its output for the owner (§6). The gate does not block the change | P-10 | [ci] gate-weakening report |

## 5. Adopting these guidelines in a project

1. Pin a tagged version of this repository (`vMAJOR.MINOR.PATCH`) in the project's coding-guide document.
2. Copy or extend the baseline files of [`configs/`](../configs/). A project may tighten a rule; it must not loosen one without a suppression-file entry.
3. Add project rules in a project profile that cites the rule it extends (for example "extends GO-PRE-7"). A project rule must not restate a rule from here.
4. A project must not renumber or reword a rule ID from here.

## 6. Exceptions and suppressions

A rule that a piece of code cannot meet must be an entry in `lint-suppressions.yaml` at the repository root. Each entry has: the path; either `linter:` (the tool) with `rule:` (the tool's rule name) or, for a guideline rule that no linter checks, `guideline:` with that rule's ID; an owner; a reason that cites a tracked ID; and an expiry date. The `owner` field names the role accountable for removing the entry; it is not the repository owner who approves the entry (GEN-19). The expiry must be at most 12 months after the date the entry is added or renewed, and the owner may renew it.

CI must fail on an expired entry, and on an unused `linter:` entry. The unused-entry check does not apply to a `guideline:` entry; the verifier session checks that the code at `path` still needs it. Only the code owner adds an entry; an author never adds one to get green (GEN-19). In v0.4.0 the gate does not block an entry. In a project, the project's own gate must list every added, extended or renewed entry, loosened baseline setting and test exclusion in its output for the owner; the scanner for this is not shipped in v0.4.0.

```yaml
- path: internal/parser/legacy.go
  linter: gocognit
  rule: cognitive-complexity
  owner: parser-maintainer
  reason: "TRACK-123: replaced by the streaming parser"
  expires: 2026-12-31
- path: internal/api/legacy_names.go
  guideline: GEN-13
  owner: parser-maintainer
  reason: "TRACK-456: names fixed by a legacy wire format"
  expires: 2026-12-31
```

## 7. Review rubric

For each changed file the verifier session answers, in its report, and fails the change on a "no":

1. Does every name match the glossary and the contract, with no new synonym? (P-6)
2. Is each comment on the GEN-5 list, consistent with the code, and not replaceable by a name, a type, a named constant or an extracted function? With every comment except contracts removed, would a reader still know what each changed function does? (P-12, GEN-13)
3. Does every concurrent task (goroutine, thread, promise, async task, subprocess) have an owner, a stop condition and a join, and every queue a bound and a full policy? (P-1, P-2, P-3)
4. Is ownership of every shared buffer and handle stated? (P-1)
5. Is every error at a public boundary typed and mapped to a reason code, with no internal detail leaked? (P-4)
6. Could any log record carry personal data, a credential or a secret?
7. Is every input from outside the process validated before use, and does each parser have a fuzz target? (P-9)
8. Is there a suppression, golden file or test that restates the implementation instead of the specification?
9. Can each changed unit be built and tested without the units that depend on it, and does it import only what is allowed? (P-6, P-7)
10. Do time, randomness and environment enter through injected dependencies, so the tests never sleep? (P-5)
11. Can an operator see from logs, metrics and traces alone what the change does, when it fails (by reason code) and how full its bounds are, with every label from a closed set and no per-item logging on a hot path? (P-11)

## 8. Versioning of this repository

- A rule ID is never reused or renumbered. A withdrawn rule keeps its ID and gains the line "Withdrawn in vX.Y.Z: <reason>".
- A new rule or a stricter rule is a MINOR version. A wording fix is a PATCH version. Removing or loosening a rule is a MAJOR version.
- A deleted, withdrawn or weakened rule needs a MAJOR version, a CHANGELOG entry that names the rule and the reason, and the repository owner's approval; in v0.4.0 the owner gives it by reviewing the gate-weakening report before the release. A weakened rule is a row whose [lint] enforcer becomes [review], whose limit gets looser, or whose "must" becomes "should".
- Every change is recorded in [CHANGELOG.md](../CHANGELOG.md).
