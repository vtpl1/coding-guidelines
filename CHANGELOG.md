# Changelog

> Every change to a rule, its enforcer or a baseline configuration, newest first. Versioning: [common coding guidelines §8](guidelines/common-coding-guidelines.md#8-versioning-of-this-repository).

## 0.4.0 (unreleased)

- New principle P-13 "Data is never lost silently" and an objective bullet for it.
- New [data-safety coding guidelines](guidelines/data-safety-coding-guidelines.md), DATA-1 to DATA-11: reads that tell complete from failed, inferred deletion only on a complete read of the authority, named policy deletion, per-cycle bounds, quarantine before removal, crash-safe ordering, counted and alerted destruction, failure-injection tests, mutation testing of destructive code, critical-path units, and a stated failure direction.
- New rules GEN-14 to GEN-19: no disabled tests, no assertion-free tests, no silent edits to assertions or golden files, mutation testing of critical paths, a vetting check for new dependencies, and owner approval of every change that weakens a gate.
- Verifier wording: every guideline file is read by implementer and verifier sessions, human or agent; `[review]` means the verifier session answers the rubric question the rule cites; TS-TOOL-3 is a baseline change under GEN-19.
- Suppressions (common §6): an entry for a rule no linter checks names `guideline:` with a rule ID instead of `linter:` and `rule:`, the unused-entry check applies only to `linter:` entries, expiry is at most 12 months after the date the entry is added or renewed and renewable, in a project the gate must list every added, extended or renewed entry, loosened baseline and test exclusion for the owner (the scanner is not shipped in v0.4.0), and the example owner is a role.
- A deleted, withdrawn or weakened rule needs a MAJOR version, a CHANGELOG entry naming it and the repository owner's approval, given in v0.4.0 by reviewing the gate-weakening report before the release (common §8, README "Changing a guideline").
- Review rubric (common §7) as three tables with stable IDs: general questions R-1 to R-11 (same order as questions 1 to 11; compound ones split into lettered sub-questions; questions 3, 6 and 11 widened by sub-questions R-3c (deadlines, SEC-13), R-6b (self-redacting types, SEC-8) and R-11e to R-11j (OBS-1, OBS-3, OBS-5, OBS-6, OBS-11, OBS-15); questions 6 and 8 phrased so that "no" names the defect) and new R-12 (vetted security mechanisms); block R-D (destructive code), R-D1 to R-D11, one per DATA rule, with `path:line` evidence for every "yes", and R-D10a checking that a deletion treated as not destructive only removes a cache or derived data the code rebuilds; block R-T (test and gate integrity), R-T1 to R-T6, one per GEN-14 to GEN-19. An unanswered question counts as "no". Every `[review]` enforcer in the common, data-safety, secure and observability files now cites its question, GEN-14 to GEN-19 gain `[review] R-T1` to `R-T6`, and the verifier check that a `guideline:` suppression is still needed is R-T6b. GEN-2 is reworded without "small"; its limits are unchanged. Every changed enforcer is listed in the [audit table](docs/design/data-safety-and-gate-integrity-audit.md).
- Gate-weakening report: `python -m guidelines_check report` lists every rule of this repository that is deleted, withdrawn or weakened since a base tag. It detects and reports; it does not block.

## 0.3.0 (2026-10-09)

- New principle P-12 "Code explains itself", an objective bullet for it, and rubric question 2 extended to ask whether a reader can follow the code with its comments removed.
- New rule GEN-13: names state purpose or meaning, single-letter names only where allowed, and code that needs a "what" comment is extracted into a named function, constant or type instead.
- GEN-5 now also serves P-12, and names the shell usage comments of SH-STY-2 as contract doc comments.

## 0.2.0 (2026-10-09)

- New principle P-11 "Observable by design", an objective bullet for it, and rubric question 11.
- New [observability coding guidelines](guidelines/observability-coding-guidelines.md), OBS-1 to OBS-18: telemetry schema, structured logs and levels, log-once, golden signals, visible bounds, closed-set labels, W3C trace context, spans, liveness and readiness, build information, debug endpoints, telemetry tests, bounded telemetry.
- New language rules: GO-PRE-26 to GO-PRE-30, CPP-PRE-9, CPP-PRE-10, TS-PRE-9, TS-PRE-10, TS-SAF-4, PY-PRE-9, PB-PRE-9 to PB-PRE-11.
- Stricter: SH-PRE-7 (one `log` function, stdout for data only); GO-PRE-6 (one error-mapping interceptor, replacing a restatement of SEC-10); SEC-8 (now covers span attributes and baggage).
- Baselines: forbidigo bans `otel.Set*` outside `main` and depguard bans `net/http/pprof` and `expvar` outside `cmd/` (Go); ruff selects `LOG` and `G` (Python); ESLint restricts OpenTelemetry SDK and exporter imports (TypeScript).
- Fixed: the common §5 example cited a non-existent rule ID.

## 0.1.0 — draft (2026-10-09)

- First draft: common, secure, Go, C++, TypeScript, Python, shell and protobuf guidelines; baseline configurations. Seeded from the VRTCX coding guide (E16, accepted 2026-10-04) with project-specific rules removed.
