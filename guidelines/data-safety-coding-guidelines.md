# Data-safety coding guidelines

> The rules for code that deletes, overwrites, truncates, drops, prunes or evicts data, which every language guideline builds on. Read by every implementer and verifier session, human or agent, working on code that destroys data, including the verifier sessions checking it.

**Version:** 0.3.0 (2026-10-09). Base: [common coding guidelines](common-coding-guidelines.md), principle P-13. Projects list their units that destroy data in the "Critical paths" table of their project profile (DATA-10).

## 1. Why data safety needs rules of its own

Code that destroys data is the code whose mistakes cannot be undone: database syncers and replicators that mirror deletes and make a target identical to a source, site agents and updaters that prune releases and swap their own binary, recorders and media stores that delete the oldest segments below a free-space mark, and data bridges that move records between stores. Today no rule names these operations. The closest are P-4 (errors are values) and SEC-9 (fail closed), and neither says what a syncer may delete after a failed read.

Two patterns set the bar. A syncer deletes on a standby only after a successful, complete read of the active side, with a per-cycle cap that alerts and skips. A retention runner may keep evicting for a fixed number of consecutive failed disk probes, using the last good free-space reading, so a disk-saturation storm still drains: a deliberate, bounded, documented decision to act on stale input. The rules below require the first pattern everywhere and allow the second when it is stated and bounded. They must never force a recorder to stop freeing space, because losing all new recordings is worse than losing the oldest by policy.

## 2. Terms

- **Destructive operation**: deletes, overwrites, truncates, drops, prunes, evicts or compacts away data. Rewriting a cache or regenerating derived data, when the code itself rebuilds it from a source it can name, is not destructive. Every inferred deletion is destructive, and data whose only other copy is the authority an inferred deletion follows is never derived data.
- **Policy deletion**: destroys data because a stated rule says so, and selects only on attributes of the local data or store: age, size, count, local free space, retention period. The loss is intended. The rule's own parameters (the values it applies to the attributes above, such as a retention period or a free-space threshold, read from configuration, local or central) are not data in another source. A failed read of them, or a value outside its stated valid range, falls under DATA-1, and the deletion keeps using its last good parameters within the bound of DATA-3. Examples: retention of recordings, release pruning, clip cleaning.
- **Inferred deletion**: destroys data because another source seems not to have it, or seems to have a newer version. A deletion is inferred, whatever it is called, whenever what it selects depends on the content or the absence of data in another source. Examples: mirroring a delete to a standby, reconciling a target to a source, removing "orphaned" files or rows, a rollback that discards a newer state.
- **Authority**: the source an inferred deletion follows.

## 3. Rules

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| DATA-1 | A read whose result can lead to a destructive operation must return a result that tells apart *complete*, *empty*, *partial* and *failed*. A failed, timed-out or partial read must never be turned into empty, zero or a default value, except a last good reading or last good parameters used as DATA-3 allows | P-13, P-4 | [lint] per language file (error-swallowing checks); [review] R-D1 |
| DATA-2 | An inferred deletion must follow only a complete, successful read of the authority in the same cycle (every page read to its end, no error, no timeout), or an explicit record of the deletion (a tombstone or delete log). Absence from a read is never evidence by itself | P-13 | [test] DATA-8; [review] R-D2 |
| DATA-3 | A policy deletion must name its rule (age, size, count, local free space, retention period) in configuration, the project profile or a design document in the repository, and must select only what that rule selects, oldest or lowest-priority first. A parameter of the rule read from configuration, local or central, must be checked against a stated valid range when it is read (P-9), and a value outside the range is treated as a failed read under DATA-1. The deletion may act on stale input (a last good reading or last good parameters) only within a stated bound of time or attempts, with the reason written beside the code | P-13, P-2 | [review] R-D3 |
| DATA-4 | Each destructive step must have a per-cycle bound (count, fraction or bytes). An inferred deletion, or a destructive operation that is neither a policy nor an inferred deletion (for example deleting segments detected as corrupt), that would exceed it must stop, raise an alert and wait for confirmation (a later verified cycle or an operator). For a policy deletion the policy is the bound, and an alert must fire without stopping when the amount destroyed in a cycle exceeds a stated expected rate (count or bytes per cycle). A one-shot destructive operation (a migration) counts as one cycle | P-13, P-2 | [test]; [review] R-D4 |
| DATA-5 | Data that cannot be rebuilt from another named source should be moved aside (quarantine, conflicts store, trash with its own retention) before it is removed, unless the project profile or a design document in the repository states that immediate, irreversible removal of that data is intended | P-13 | [review] R-D5 |
| DATA-6 | A destructive operation of more than one step must be ordered so that a crash between any two steps leaves the data recoverable, or leaves only a harmless leftover that a later pass removes. The order and the reason must be stated beside the code. A replacement must be written in full and made durable before the old copy is removed (write, flush, sync, rename, sync the directory) | P-13, P-1 | [review] R-D6; [test] crash-point tests where the store allows |
| DATA-7 | Every destructive operation must be counted by kind, reason and outcome (done, skipped, refused at the bound), and each bound hit must raise an alert. Logging must be per batch or per state change, never per item (OBS-18) | P-13, P-11 | [review] R-D7; [test] OBS-17 |
| DATA-8 | Every destructive path must have tests that inject each failure of its inputs and steps: the read fails, times out, returns empty, returns partial, and the process stops between steps. Each test must assert that nothing beyond the policy was destroyed. Tests must replace stores with fakes that can produce each failure (P-5) | P-13, P-5 | [test] |
| DATA-9 | The tests of a destructive path must fail when its code is changed. This is the destructive-code case of GEN-17: CI must run mutation testing on the units listed under DATA-10 with the tool named in each language file and report surviving mutants. Each surviving mutant on a changed line must be killed by a new test or recorded as equivalent with a one-line reason, and the verifier session checks that. Score floors are not set here; they belong to the process guidelines ([testing-and-quality-gates §4](https://github.com/vtpl1/software-development-guidelines/blob/main/process/testing-and-quality-gates.md)) | P-13, P-5 | [ci] per language file; [review] R-D9 |
| DATA-10 | Code that performs destructive operations must sit in units named for that purpose, listed in the "Critical paths" table of the project profile (process guidelines, coding-standards §3) against critical area CA-6 "Data deletion and migration" ([review-and-verification §2.1](https://github.com/vtpl1/software-development-guidelines/blob/main/process/review-and-verification.md)), so the verifier session applies the checklist for that area. A change that adds a destructive operation outside a listed unit is a finding | P-13, P-6 | [review] R-D10 |
| DATA-11 | A unit that both reads an authority and destroys data must state its failure direction: *keep data* (the default: on doubt, do nothing and alert) or *free space* (only for a policy deletion, within DATA-3 and DATA-4). This applies the fail-closed rule of SEC-9 | P-13 | [review] R-D11 |

## 4. Per-language rules that implement these

Each language file adds its rules for DATA-1 and DATA-9, and a line in its own enforcer map.

- Go ([Go coding guidelines](go-coding-guidelines.md)): GO-PRE-31 (DATA-1: typed complete, empty, partial and failed results; errcheck, nilerr, nilnil, nilnesserr), GO-TOOL-6 (DATA-9: Gremlins on the units listed under DATA-10).
- C++ ([C++ coding guidelines](cpp-coding-guidelines.md)): CPP-PRE-11 (DATA-1: `[[nodiscard]]` result types that tell apart complete, empty, partial and failed; `bugprone-unused-return-value`, `bugprone-unused-local-non-trivial-variable`, `bugprone-empty-catch`), CPP-TOOL-5 (DATA-9: Mull on the units listed under DATA-10).
- TypeScript ([TypeScript coding guidelines](typescript-coding-guidelines.md)): TS-PRE-11 (DATA-1: discriminated unions that tell apart complete, empty, partial and failed; `no-empty`, a catch or rejection handler must bind and use its error, `no-floating-promises` without `void`), TS-TOOL-5 (DATA-9: StrykerJS on the units listed under DATA-10).
- Python ([Python coding guidelines](python-coding-guidelines.md)): PY-PRE-10 (DATA-1: typed results that tell apart complete, empty, partial and failed; `try`-`except`-`pass` and `-continue` for every exception type, `contextlib.suppress`, unused `except` bindings, broad `except`, jumps in `finally`, unstored asyncio tasks and unchecked `subprocess.run` are ruff findings), PY-TOOL-4 (DATA-9: mutmut on the units listed under DATA-10).

## 5. Rule-to-enforcer map

| Rule | Check | Kind |
|---|---|---|
| DATA-1 | error-swallowing lint checks named in each language file | lint |
| DATA-2, DATA-4, DATA-6, DATA-7, DATA-8 | failure-injection tests with fakes, crash-point tests, OBS-17 telemetry tests | test |
| DATA-9 | mutation testing of the units listed under DATA-10 (GEN-17) | ci |
| DATA-1 to DATA-7, DATA-9 to DATA-11 | rubric questions R-D1 to R-D7 and R-D9 to R-D11 (common §7.2), one per rule | review |
