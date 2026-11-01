# Audit of [review] enforcers (v0.4.0)

> One row per enforcer changed by the audit of design §7.2: each `[review]` rule either moves to `[lint]`, `[ci]` or `[test]`, or cites the rubric question of [common coding guidelines §7](../../guidelines/common-coding-guidelines.md#7-review-rubric) that covers it. Design: [data-safety and gate-integrity design](data-safety-and-gate-integrity-design.md) §7.2 and §7.3.

## Common, data-safety, secure and observability files

| Rule | Old enforcer | New enforcer or rubric question | Reason |
|---|---|---|---|
| GEN-1 | [review] | [review] R-1a, R-1b | No tool knows the project glossary; R-1a checks glossary names and synonyms, R-1b the banned unit names |
| GEN-5 | [lint] doc-comment linters; [review] | [lint] doc-comment linters; [review] R-2a, R-2c | Linters check that public API has doc comments, not which kind each comment is; R-2a checks the GEN-5 list, R-2c that no comment replaces a name |
| GEN-6 | [review] | [review] R-2b | Agreement of a comment with the code beside it needs reading both |
| GEN-13 | [review] | [review] R-2c, R-2d, R-2e | Whether a name states purpose needs reading the code; R-2e checks names, R-2c and R-2d the extraction of "what" comments |
| GEN-14 | [lint] per language file; [ci] pattern scan | [lint] per language file; [ci] pattern scan; [review] R-T1 | Ruling R3: the verifier also checks each skip for a platform condition and a tracked ID |
| GEN-15 | [lint] per language file | [lint] per language file; [review] R-T2 | Ruling R3: lint finds tests with no assertion, not assertions on something the unit cannot fail at |
| GEN-16 | [ci] diff scan | [ci] diff scan; [review] R-T3 | Ruling R3: the scan lists changed assertion lines; the verifier matches each to a brief item |
| GEN-17 | [ci] per language file | [ci] per language file; [review] R-T4 | Ruling R3: the verifier checks that each surviving mutant on a changed line is killed or recorded |
| GEN-18 | [ci] dependency diff check | [ci] dependency diff check; [review] R-T5 | Ruling R3: the one-line reason and the advisory exception need reading the change |
| GEN-19 | [ci] gate-weakening report | [ci] gate-weakening report; [review] R-T6a | Ruling R3: the verifier checks that every weakening change appears in the gate's report |
| Common §6 (`guideline:` entry still needed) | verifier session checks, no question | rubric question R-T6b | The unused-entry check of CI does not apply to `guideline:` entries |
| DATA-1 | [lint] per language file (error-swallowing checks); [review] | [lint] per language file (error-swallowing checks); [review] R-D1 | Lint finds swallowed errors, not a failed read turned into empty or a default |
| DATA-2 | [test] DATA-8; [review] | [test] DATA-8; [review] R-D2 | Classifying a deletion as inferred and finding its authorising read needs reading the code |
| DATA-3 | [review] | [review] R-D3 | The named rule, the range check of its parameters and the stale-input bound are design choices no tool can check |
| DATA-4 | [test]; [review] | [test]; [review] R-D4 | Tests prove the bound; the verifier checks that every destructive step has one and the right action at it |
| DATA-5 | [review] | [review] R-D5 | Whether data can be rebuilt from a named source, or its removal is stated as intended, is in documents, not code |
| DATA-6 | [review]; [test] crash-point tests where the store allows | [review] R-D6; [test] crash-point tests where the store allows | Crash-safe ordering and its stated reason need reading the code; not every store allows crash-point tests |
| DATA-7 | [review]; [test] OBS-17 | [review] R-D7; [test] OBS-17 | Tests prove the counters fire; the verifier checks every destructive operation has them |
| DATA-9 | [ci] per language file; [review] | [ci] per language file; [review] R-D9 | CI runs mutation testing; the verifier checks each surviving mutant is killed or recorded |
| DATA-10 | [review] | [review] R-D10 | Whether a unit is listed under critical paths is in the project profile |
| DATA-11 | [review] | [review] R-D11 | The stated failure direction is a design choice no tool can check |
| SEC-3 | [lint] gosec `G401`–`G505`, `G404`; ESLint `Math.random` ban; ruff `S311`; [review] | [lint] gosec `G401`–`G505`, `G404`; ESLint `Math.random` ban; ruff `S311`; [review] R-12a | Lint finds known weak primitives and non-CSPRNG calls, not hand-written crypto; no existing question covered it, so R-12 was added |
| SEC-5 | [lint] gosec `G304`, `G305`; [review] | [lint] gosec `G304`, `G305`; [review] R-7c | Lint covers Go only and flags the call, not the confinement to a root |
| SEC-8 | [review]; [test] log scan | [review] R-6a, R-6b; [test] log scan | A log scan finds known patterns, not every field that carries personal data |
| SEC-10 | [review]; [test] contract tests | [review] R-5b; [test] contract tests | Contract tests cover the declared errors, not every path that returns one |
| SEC-13 | [review]; [lint] per language | [review] R-3c; [lint] per language | Lint rules exist in some languages only |
| OBS-1 | [review]; [test] schema check | [review] R-11e; [test] schema check | The schema check covers declared names; renames and removals need the API-versioning check |
| OBS-3 | [review] | [review] R-11f | Matching a name to the semantic conventions needs reading both |
| OBS-5 | [review] | [review] R-11g | The level that fits an event depends on what the event means |
| OBS-6 | [review] | [review] R-11h | Which code stops propagating an error needs reading the call path |
| OBS-8 | [review]; [test] OBS-17 | [review] R-11a; [test] OBS-17 | Tests prove the signals fire; the verifier checks each request type has all four |
| OBS-9 | [review] | [review] R-11b | Finding every bound and scope needs reading the code |
| OBS-10 | [review] | [review] R-11c | Whether a label value comes from a closed set depends on where the value comes from |
| OBS-11 | [review]; [test] | [review] R-11i; [test] | Tests cover known boundaries; the verifier checks each new one |
| OBS-12 | [review] | [review] R-7a, R-6a | Inbound trace context is input (R-7a); baggage falls under SEC-8 (R-6a) |
| OBS-15 | [review] | [review] R-11j | The start record and build metric are checked per program |
| OBS-16 | [lint] per language file; [review] | [lint] per language file; [review] R-12b | Lint bans known debug packages, not every admin handler; no existing question covered it, so it is R-12b |
| OBS-18 | [review]; [test] benchmarks | [review] R-11d; [test] benchmarks | Benchmarks cover known hot paths; the verifier checks each new per-item path |

The language files (Go, C++, TypeScript, Python, shell, protobuf) are audited in their own tasks and add their rows here.

## Deferred to a MAJOR release

None so far.
