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

## Go file

| Rule | Old enforcer | New enforcer or rubric question | Reason |
|---|---|---|---|
| GO-TOOL-5 | [review] | [ci] tool scan (no `tools.go`, no `//go:build tools`, no `go run` or `go install` of `<module>@<version>` in build or CI files, each `tool` line's binary called only as `go tool <name>`) | Each part of the rule is a file name, a build constraint or a command line in a committed file, so a scan decides it |
| GO-MOD-1 | [lint] revive `var-naming`; [review] | [lint] revive `package-naming` (`user-defined-bad-names`); [review] R-1a, R-1c | revive v1.17.0 (golangci-lint v2.14.0) moved package-name checks from `var-naming` to `package-naming`, so the old citation checked nothing; the banned list is now lint; "named for what it provides" and "singular" need reading (R-1a glossary noun, new R-1c form) |
| GO-MOD-2 | [review] | [ci] regenerate and `git diff --exit-code` over `gen/`; [review] R-9c | CI proves generated code is unedited; where each file sits needs reading the layout (new R-9c) |
| GO-MOD-5 | [lint] ireturn | [lint] ireturn; [review] R-13f | "small interface" replaced by "only the methods that package calls" (§8.2); no linter counts the methods a package calls, so new R-13f checks it |
| GO-MOD-6 | [review] | [review] R-13a | Whether every method works on the zero value needs reading the type; no question covered exported API contracts, so R-13 was added |
| GO-MOD-7 | [lint] revive `exported`; [review] | [lint] revive `exported`; [review] R-13e | Lint checks a doc comment exists, not that it states the contract |
| GO-MOD-9 | [lint] staticcheck `SA1019`; [review] | [lint] staticcheck `SA1019`; [review] R-13b | Lint finds uses of deprecated identifiers, not a method added to an implemented interface or a missing `//go:fix inline` |
| GO-MOD-10 | [review] | [review] R-13c | Whether code repeats across two or more types needs reading the code |
| GO-MOD-11 | [review] | [review] R-13d | Iterator stop and `stop` calls on every path need reading the code |
| GO-MOD-13 | [review] | [review] R-9d | "much smaller dependency set" replaced by "at most half the `require` lines" (§8.2); whether a part ships or versions on its own is in the project's release plan, not code |
| GO-PRE-6 | [review]; [test] | [review] R-5c; [test] | No baseline knows the project's interceptor package, so forbidding `connect.NewError`/`status.Error` elsewhere would need a project path; new R-5c checks the single mapping layer |
| GO-PRE-7 | [lint] modernize `waitgroupgo`, govet `waitgroup`; [review]; [test] GO-TST-4 | [lint] modernize `waitgroupgo`, govet `waitgroup`; [review] R-3a; [test] GO-TST-4 | Lint finds old WaitGroup idioms, not a goroutine without a join |
| GO-PRE-8 | [review] | [review] R-3d | "Prefer synchronous functions" rewritten as a must-with-exceptions rule (§8.2); new R-3d checks it |
| GO-PRE-10 | [review] | [review] R-3b | Queue bound and full policy is R-3b |
| GO-PRE-11 | [review] | [review] R-3e | No linter tracks which goroutine sends on a channel; new R-3e |
| GO-PRE-12 | [review] | [review] R-3f | Reliance on `select` order is a property of the surrounding logic; new R-3f |
| GO-PRE-16 | [review] | [review] R-6a | R-6a widened to runtime labels printed in crash traces |
| GO-PRE-19 | [review]; [test] log scan | [review] R-6b; [test] log scan | Self-redacting types are R-6b |
| GO-PRE-21 | [review]; [test] power-cut tests where durability matters | [review] R-14; [test] power-cut tests for each durability point the design states | Durability points are stated in the design; no question covered batching and sync placement, so R-14 was added; "where durability matters" is replaced by the design's list of durability points |
| GO-PRE-27 | [review]; [test] | [review] R-11i, R-11f; [test] | Transport-level propagation is R-11i; route-template span names follow the semantic conventions (R-11f) |
| GO-PRE-30 | [review] | [review] R-11k, R-11b | Runtime metrics per program are new R-11k; per-channel, pool and `errgroup` metrics are R-11b |
| GO-SAF-4 | [lint] govet `cgocall`; [review] | [lint] govet `cgocall`; [review] R-4a | `cgocall` finds pointer passing, not memory C keeps after the call; new R-4a |
| GO-SAF-5 | [review] | [review] R-4b | Read-only use and clipping depend on what the receiver does; new R-4b |
| GO-SAF-6 | [review]; [test] | [review] R-4c; [test] | Use after return to a pool needs reading the returner; new R-4c |
| GO-SAF-10 | [lint] gosec `G304`; [review] | [lint] gosec `G304`; [review] R-7c | `G304` flags variable paths, not a missing `os.Root`; R-7c widened to root-confined file APIs |
| GO-SAF-11 | [review] | [review] R-7d | "should" gains its exception (§8.2); a depguard ban on v1 would make the rule a must, so the choice stays with the verifier (new R-7d) |
| GO-PERF-3 | [lint] gocritic `hugeParam`, `rangeValCopy`; [review] | [lint] gocritic `hugeParam`, `rangeValCopy`, `deferInLoop`; [review] R-15 | `deferInLoop` was already enabled for this rule; boxing and per-item map keys need reading the hot path; new R-15 |
| GO-PERF-4 | [review]; [test] use-after-release build tag | [review] R-4d; [test] use-after-release build tag | Retain on keep needs reading the holder; new R-4d |
| GO-TST-1 | [review] | [review] R-8a | Whether a test name is a sentence about behaviour needs reading it; new R-8a |
| GO-TST-5 | [review] | [review] R-8b, R-T3 | Whether a specification fixes an output byte for byte is in the specification; regenerated golden files are R-T3 |
| GO-TST-7 | [ci] `go test` | [ci] `go test`; [lint] testableexamples | An example without `// Output:` compiles but never runs; testableexamples finds it |
| GO-TST-8 | [review] | [review] R-10a | R-10 asks for injected time and randomness, not the specific in-memory server and test-random hook, so R-10a was added |

New Go rows (no old enforcer): GO-TOOL-6 (GEN-17, DATA-9: Gremlins v0.6.0), GO-MOD-23 (GEN-18: proxy `.info` age check), GO-PRE-31 (DATA-1: errcheck, nilerr, nilnil `only-two: false`, nilnesserr), GO-TST-9 (GEN-14: forbidigo skip pattern, build-constraint scan), GO-TST-10 (GEN-15: assertion scan; golangci-lint v2.14.0 has no such linter).

## C++ file

| Rule | Old enforcer | New enforcer or rubric question | Reason |
|---|---|---|---|
| CPP-TOOL-4 | [ci] | [ci] manifest scan (`"default-features": false` or a non-empty `"$all-default-features-used"`; protobuf and gRPC in `overrides`); [review] R-9e | "should" gains its exception, written as a fixed `$` field so the scan decides it; whether the project really uses every default feature needs reading the callers, so new R-9e |
| CPP-MOD-1 | [review] | [ci] CMake scan (no `include_directories`, `link_directories` or `link_libraries`; `target_include_directories` names only the target's own `include/`, `src/` and binary directory, bare or in `$<BUILD_INTERFACE:…>`, plus `$<INSTALL_INTERFACE:include>`; `target_link_libraries` names project or imported targets, and plain system libraries only from the profile's list); [review] R-9c, R-9b | Directory-scoped commands and path arguments in committed CMake files decide "link by name"; where each header sits is the layout question R-9c, what a target may link is R-9b |
| CPP-MOD-3 | [review] | [review] R-4f, R-13g | "small RAII class" replaced by "holds that one handle and no other owned resource and releases it in its destructor" (§8.2); no baseline knows which headers belong to a wrapped API, so new R-4f (wrapping on acquisition) and R-13g (no wrapped type in a public header) |
| CPP-PRE-6 | [review] | [lint] `bugprone-unsafe-functions` (`CustomFunctions`: `detach` of `std::thread` and `std::jthread`); [ci] `std::thread` scan outside listed pools; [review] R-3a | clang-tidy 22.1.8 matches member functions by qualified name (verified by a run); it does not match a constructor, so a scan finds `std::thread` objects; the stop condition and join stay R-3a |
| CPP-PRE-7 | [review]; [ci] TSan | [lint] `modernize-use-scoped-lock`; [review] R-3g; [ci] TSan | `modernize-use-scoped-lock` (on through `modernize-*`) flags `std::lock_guard`; one mutex per invariant needs reading the invariants, and no question covered it, so R-3g was added |
| CPP-PRE-9 | [review] | [ci] output scan of library sources; [review] R-11l | Writes to stdout or stderr are named identifiers in library sources, so a scan decides them; whether a unit chooses a backend and logs through its host's interface needs reading, and no question covered it, so R-11l was added |
| CPP-PRE-10 | [review] | [review] R-11d | Per-item paths that count instead of logging are R-11d |
| CPP-SAF-2 | [review]; [ci] ASan | [lint] `bugprone-dangling-handle`; [review] R-4e; [ci] ASan | `bugprone-dangling-handle` (on through `bugprone-*`) flags a `std::span` or `std::string_view` built from a temporary; views in members and iterators need reading, and no question covered views, so R-4e was added |
| CPP-TST-2 | [review] | [ci] sleep scan of test sources; [review] R-10 | A sleep call is a named function in a test source, so a scan decides it; time entering through an injected clock is R-10 |

New C++ rows (no old enforcer): CPP-TOOL-5 (GEN-17, DATA-9: Mull 0.36.0 with `mull-22`, `gitDiffRef`, `mull-runner --include-not-covered`), CPP-TOOL-6 (GEN-18: registry baseline commit at least 30 days old, added ports and pinned versions present at that commit), CPP-PRE-11 (DATA-1: `[[nodiscard]]` result types, `bugprone-unused-return-value`, `bugprone-unused-local-non-trivial-variable`, `bugprone-empty-catch` with no ignore keywords; `std::ignore` and the `CheckedReturnTypes` listing by new R-D1c), CPP-TST-3 (GEN-14: `GTEST_SKIP`, `DISABLED_`, GoogleTest filters, CTest selection options in short and long form, test-preset `filter`, `CTEST_CUSTOM_TESTS_IGNORE` and `ctest_test()` selection arguments; platform or architecture `#if` or CMake `if` with a tracked ID), CPP-TST-4 (GEN-15: assertion scan; neither clang-tidy 22.1.8 nor GoogleTest has such a check). Decidable wording: CPP-TOOL-4 and CPP-SAF-4 state their exceptions with "unless"; CPP-PRE-2 replaces "real shared ownership" with "two or more owners can each be the last to release the object".

## TypeScript file

| Rule | Old enforcer | New enforcer or rubric question | Reason |
|---|---|---|---|
| TS-TOOL-3 | [review] | [review] R-T6c | A typescript-eslint version change is a baseline change under GEN-19 whether or not it loosens a setting; R-T6a covers loosened settings only, so new R-T6c checks that the version change is in the gate's report |
| TS-PRE-5 | [lint] `no-floating-promises`, `no-misused-promises` | [lint] `no-floating-promises` (`ignoreVoid: false`), `no-misused-promises` | The rule bans every fire-and-forget call, but the baseline let `void promise` through (`ignoreVoid` defaults to `true`); the option now matches the text, so the enforcer is stricter |
| TS-PRE-6 | [review] | [review] R-3h | "long-running" replaced by a closed list (network, file or IPC I/O, a stream read, a timer wait, an await inside a loop), at least as wide as the old reading; no lint rule finds a missing `AbortSignal` or an unremoved listener, so new R-3h |
| TS-PRE-8 | [review] | [review] R-7a | Parsing outside data by a schema before use is R-7a; `strictTypeChecked`'s `no-unsafe-*` rules flag use of an `any` but not an `as` cast of parsed data |
| TS-PRE-10 | [review] | [review] R-11m, R-11h | Whether a program registers `error` and `unhandledrejection` handlers that report through the telemetry module needs reading its start; no question covered it, so new R-11m; log-once is R-11h |
| TS-SAF-1 | [lint] `no-eval`, `no-new-func`, `no-restricted-properties`, `no-restricted-syntax` | [lint] same; [review] R-12c | "strict Content Security Policy" replaced by the closed list of the strict CSP (nonce or hash with `'strict-dynamic'`, `object-src 'none'`, `base-uri 'none'`, no `'unsafe-eval'`); the header is set by the server or page, not in linted code, so new R-12c |
| TS-SAF-4 | [review] | [review] R-11n | Which origins receive trace headers depends on the telemetry module's list and each request's target; no question covered it, so new R-11n |
| TS-TST-1 | [review] | [lint] `no-restricted-syntax` (`setTimeout`/`setInterval` inside `new Promise`), `no-restricted-imports` (`timers/promises`) in test files; [review] R-10 | The usual wall-time waits in a test are a selector or an import, so lint finds them (verified by a run); time entering through fake timers or an injected clock is R-10 |
| TS-TST-2 | [review] | [ci] test configuration check (Vitest `sequence.shuffle`, `restoreMocks`, `unstubGlobals`, `unstubEnvs`; Jest `randomize`, `restoreMocks`); [review] R-8c | Shuffled order and automatic restore are settings in the committed test configuration, so a check decides them; a leftover listener or timer needs reading the test, and no question covered test independence, so new R-8c |

New TypeScript rows (no old enforcer): TS-TOOL-5 (GEN-17, DATA-9: StrykerJS 10.0.0 with `mutate` on changed line ranges of critical-path modules; `// Stryker disable` banned by `no-warning-comments`), TS-TOOL-6 (GEN-18: npm `min-release-age=30`, pnpm `minimumReleaseAge: 43200`, Yarn `npmMinimalAgeGate: "30d"` or Bun `minimumReleaseAge = 2592000`, exclusions only for a named advisory, and a registry publish-time check of each added package), TS-PRE-11 (DATA-1: discriminated union results; `no-empty`, `CatchClause[param=null]`, parameterless rejection handlers and `void` of an identifier in a catch or rejection handler banned, `preserve-caught-error` with `requireCatchParameter`, `no-unused-vars` with `caughtErrors: "all"`, `no-floating-promises` with `ignoreVoid: false`), TS-TST-3 (GEN-14: `@vitest/eslint-plugin` 1.6.27 `no-disabled-tests`, `no-focused-tests`, `no-commented-out-tests`, `warn-todo` on the union of Vitest's and Jest's default test file sets (`*.test.*`, `*.spec.*`, `test.*`, `spec.*`, `__tests__/**`); platform forms Vitest `skipIf`/`runIf` on any receiver (any other condition fails CI), Jest `(cond ? describe.skip : describe)`, `node:test` `skip` option, each on `process.platform` or `process.arch` with a tracked ID; `node:test` skips, Vitest, Jest and `node --test` selection arguments (also from `NODE_OPTIONS` and Node configuration files), selecting configuration keys and exclusions by `[ci]` scan), TS-TST-4 (GEN-15: `expect-expect`, `valid-expect`, `no-standalone-expect`, `no-conditional-expect`; `node:test` assertion scan). Ruling R18: GEN-14 bans skips, not frameworks, so TS-TST-3 allows `node:test` (its skips are covered by the `[ci]` scan) and the baseline leaves `vitest/no-import-node-test` off. Ruling R17: StrykerJS and `@vitest/eslint-plugin` are pinned at the newest release at least 30 days old on 2026-11-01. TS-PRE-5 gains `ignoreVoid: false`, matching its "no fire-and-forget" text. The TypeScript file has no "should" rule.

## Python file

| Rule | Old enforcer | New enforcer or rubric question | Reason |
|---|---|---|---|
| PY-TOOL-2 | [lint] `ruff check --ignore-noqa` (ruff has no setting that disables `# noqa`, so CI passes the flag to enforce GEN-7), `ruff format --check` | [lint] same, with the note that `--ignore-noqa` also disables `# ruff: disable[…]` block comments | Not a [review] rule; the enforcer cell gains a clarification only: ruff 0.16.10 has block suppression comments, and a run showed `--ignore-noqa` reports findings inside them, so GEN-7 needs no further setting |
| PY-MOD-1 | [review] | [review] R-9c, R-9g | "thin `main()`" replaced by a closed list (the script module holds only imports, constants, `main()` and the `__main__` guard; `main()` only reads arguments, configuration and environment, sets up logging, calls package functions and returns the exit code), at least as strict as the old reading; where code sits is the layout question R-9c, and no question covered the shape of a script, so new R-9g |
| PY-MOD-2 | [lint] ruff `PLW0603`; [review] | [lint] ruff `PLW0603`; [review] R-9f | ruff has no rule that finds I/O or logging setup at import; no question covered import-time work, so new R-9f (R-9 widened to "importing it does no work") |
| PY-MOD-4 | [review] | [review] R-13h | ruff checks that `__all__` is well formed (`PLE0604`, `PLE0605`), not that a module declares its public API; no question covered it, so new R-13h |
| PY-PRE-4 | [lint] ruff `PLW1510`; [review] | [lint] ruff `PLW1510`; [review] R-3c | `PLW1510` finds a missing `check`; ruff 0.16.10 has no rule for a missing subprocess `timeout`, which is the deadline across a process boundary of R-3c |
| PY-PRE-5 | [review] | [lint] ruff `RUF006`; [review] R-3a, R-3d | `RUF006` (on through `RUF`) finds an `asyncio.create_task` or `ensure_future` result that is not stored, a task that can outlive its starter; owner, stop and join of each task need reading (R-3a, R-3d) |
| PY-PRE-6 | [review] | [review] R-10 | "library code" replaced by a closed definition (every module except the script module of PY-MOD-1 and test files), and `os.getenv` named as a read of `os.environ`; a `TID251` ban cannot be lifted for the script module without also lifting the GEN-14 bans there, so injected time and environment stay R-10 |
| PY-STY-4 | [review] | [review] R-13i | "should" gains its exception (`@dataclass(slots=True)` when instances must change after construction, design §8.2's example), and "data carrier" a definition at least as wide as the old reading (a class whose methods, other than `__init__`, `__post_init__`, alternate constructors and validation of its fields, only read its fields); no ruff rule requires frozen or slotted dataclasses, and no question covered data carriers, so new R-13i |
| PY-TST-3 | [review] | [lint] ruff `S108`; [review] R-8d | `S108` (on through `S`) flags a fixed temporary path such as `/tmp/…`; temporary files made through `tempfile` or `tmp_path` need reading the test, and no question covered them, so new R-8d |

New Python rows (no old enforcer): PY-TOOL-4 (GEN-17, DATA-9: mutmut 3.8.0, the newest release at least 30 days old, with pytest as runner on a Linux job (a `unittest` repository passes `-o python_files=test*.py`; pytest as mutation runner only does not breach PY-TST-1); Windows-only critical-path code is a GEN-11 platform exception through a `guideline: PY-TOOL-4` entry, with R-T4 answered by naming the failing test per changed line, as CPP-TOOL-5 (ruling R19); `only_mutate` on critical-path modules, no `do_not_mutate`, `do_not_mutate_patterns` or `mutate_only_covered_lines`; per function, since mutmut has no changed-lines option; `# pragma: no mutate` in every form banned by a scan), PY-TOOL-5 (GEN-18: uv 0.9.17+ `exclude-newer = "30 days"`, pip 26.1+ `--uploaded-prior-to P30D`, PDM 2.26.8+ `pdm lock --exclude-newer 30d` or Poetry 2.4.0+ `solver.min-release-age = 30`, exclusions only for a named advisory, and a PyPI upload-time check of each added package), PY-PRE-10 (DATA-1: typed complete, empty, partial and failed results; `S110` and `S112` with `check-typed-exception = true`, `contextlib.suppress` banned by `TID251`, `SIM105`, `F841`, `E722`, `BLE001`, `B012`, `RUF006`, `PLW1510`), PY-TST-4 (GEN-14: `TID251` bans `pytest.skip`, `pytest.mark.skip`, `pytest.importorskip`, `pytest.xfail`, `pytest.mark.xfail`, `pytest.exit`, `unittest.skip`, `unittest.SkipTest`, `unittest.expectedFailure`, also through `unittest.case`, and `_pytest.outcomes` `skip`, `Skipped`, `xfail`, `XFailed`, `exit`, `Exit`; platform forms `pytest.mark.skipif`, `unittest.skipIf` and `unittest.skipUnless` on `sys.platform`, `os.name`, `platform.system()` or `platform.machine()` with a tracked ID; `empty_parameter_set_mark = fail_at_collect`; test files `test*.py` and `*_test.py` (union of `unittest` and pytest defaults) and `conftest.py`; `self.skipTest`, aliases (whole identifiers and exact string literals, not substrings), `__test__ = False`, `load_tests`, `collect_ignore`, collection hooks in test files, `conftest.py` and every module pytest loads as a plugin, a missing `empty_parameter_set_mark = fail_at_collect`, narrowing configuration keys, pytest and `unittest` selection arguments and pytest arguments that run no test (`--co`, `--setup-only`, `--setup-plan`, `--fixtures`, `--fixtures-per-test`, `--markers`), also from `addopts`, `PYTEST_ADDOPTS` and `-o`, by `[ci]` scan), PY-TST-5 (GEN-15: assertion scan; `B011`, `B015`, `B017`, `F631`, `PLW0129` and the pytest `raises`/`warns` checks `PT010`, `PT011`, `PT012`, `PT015`, `PT017`, `PT029`, `PT030`, `PT031`; `PT009` and `PT027` stay off, since they reject `unittest` assertions that PY-TST-1 allows). Decidable wording: PY-STY-3 and PY-STY-4 state their exceptions with "unless"; PY-SAF-2 replaces "on untrusted data" with every `pickle` deserialisation, which is what `S301` already flagged. This repository's `tools/` follows the new baseline: `contextlib.suppress` in `checks.py` is replaced by a non-raising `matching_ids` in `parse.py`, and the test helper that skipped when git is missing now fails instead.

## Deferred to a MAJOR release

None so far.
