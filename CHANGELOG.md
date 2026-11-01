# Changelog

> Every change to a rule, its enforcer or a baseline configuration, newest first. Versioning: [common coding guidelines §8](guidelines/common-coding-guidelines.md#8-versioning-of-this-repository).

## 0.4.0 (unreleased)

- New principle P-13 "Data is never lost silently" and an objective bullet for it.
- New rules GEN-14 to GEN-19: no disabled tests, no assertion-free tests, no silent edits to assertions or golden files, mutation testing of critical paths, a vetting check for new dependencies, and owner approval of every change that weakens a gate.
- Verifier wording: every guideline file is read by implementer and verifier sessions, human or agent; `[review]` means the verifier session answers the rubric question the rule cites; TS-TOOL-3 is a baseline change under GEN-19.
- Suppressions (common §6): an entry may name `rule:` with a rule ID, the unused-entry check applies only to `linter:` entries, expiry is at most 12 months and renewable, and the example owner is a role.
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
