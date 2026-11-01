# Common coding guidelines

> The objective, principles and rules that every language guideline in this repository builds on. Read by every implementer and verifier session, human or agent, before the language file for the code they touch.

**Version:** 1.0.0 (unreleased). Language files: [index](../README.md#guidelines).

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
| GEN-1 | Names must come from the project glossary and its contract types. One concept has one name across all units. Units named `util`, `common`, `helpers`, `misc` or `manager` must not exist | P-6 | [review] R-1a, R-1b |
| GEN-2 | A function must have at most 60 lines, 40 statements, 5 parameters, nesting depth 4, cognitive complexity 15 | P-6 | [lint] per language file |
| GEN-3 | A closed set must be an enum type, and every `switch` on it must be exhaustive with no catch-all default. A number from a specification must be a named constant that cites the section | P-4 | [lint] per language file |
| GEN-4 | Global mutable state and import-time side effects must not exist. Dependencies (logger, clock, configuration, stores) must be passed in | P-8 | [lint] per language file |
| GEN-5 | Comments must be one of: a contract doc comment on public API (in shell, the file and function usage comments of SH-STY-2); a "why" comment that cites a tracked ID; an invariant comment on unsafe code, foreign-function calls, concurrency or crypto; a licence header; a TODO that cites a tracked item | P-10, P-12 | [lint] doc-comment linters; [review] R-2a, R-2c |
| GEN-6 | A change to code must change the comment beside it in the same edit | P-10 | [review] R-2b |
| GEN-7 | Inline suppressions (`//nolint`, `NOLINT`, `eslint-disable`, `# noqa`, `# shellcheck disable`, `# type: ignore`) must not be used. An exception is an entry in the suppression file (§6) | P-10 | [lint] per language file; [ci] |
| GEN-8 | Formatting must be the formatter's output. Line limits: 120 characters in Go, 100 in C++, TypeScript, Python, shell and protobuf | P-10 | [lint] per language file |
| GEN-9 | Warnings must be errors in every tool | P-10 | [ci] |
| GEN-10 | Text files must be committed with LF line endings (`.gitattributes`: `* text=auto eol=lf`) and UTF-8 without BOM | P-10 | [ci] [`.gitattributes`](../.gitattributes), [`.editorconfig`](../.editorconfig) |
| GEN-11 | Code must build and test on every platform the project supports. A platform exception must be recorded | P-5 | [ci] |
| GEN-12 | Each tool version must be pinned in the project; a floating version (`latest`, a range, an unpinned image tag) must not be used | P-5 | [ci] |
| GEN-13 | Names of functions, methods, variables, parameters and fields must state purpose or meaning, not type or implementation (`isExpired`, not `flag`; `retryDelay`, not `d2`). A single-letter name is allowed only for a loop index, a short lambda parameter or where a language file allows it. Code that needs a comment to say *what* it does must instead be extracted into a function, a named constant or a type whose name says it | P-12 | [review] R-2c, R-2d, R-2e |
| GEN-14 | A test must not be disabled, skipped or excluded from the run (`t.Skip`, `@pytest.mark.skip`, `it.skip`, `xit`, `GTEST_SKIP`, `DISABLED_` prefixes, `#[ignore]`, build tags or filters that drop tests), except for a platform the test cannot run on (GEN-11). Such a skip must carry a condition in code and a reason that cites a tracked ID. A skip without both fails the gate | P-10 | [lint] per language file; [ci] pattern scan; [review] R-T1 |
| GEN-15 | Every test must assert something its unit controls. A test with no assertion, or whose only assertion is that no error or panic occurred when the function cannot fail, is a defect | P-5 | [lint] per language file; [review] R-T2 |
| GEN-16 | A change must not remove an assertion, widen a tolerance, change an expected value or regenerate a golden file, unless its brief names the behaviour change that requires it. The verifier session lists every such edit in its report with the brief item that allows it | P-5 | [ci] diff scan; [review] R-T3 |
| GEN-17 | The tests of every unit listed under critical paths in the project profile must fail when its code is changed. CI must run mutation testing on those units with the tool named in each language file. Each surviving mutant on a changed line must be killed by a new test or recorded as equivalent with a one-line reason. Score floors stay in the process guidelines. DATA-9 is the destructive-code case of this rule | P-5 | [ci] per language file; [review] R-T4 |
| GEN-18 | A new direct dependency must exist on its official registry under the exact name used, have been published at least 30 days before it is added, carry a licence on the project's allow list, and have a one-line reason in the change that says why the standard library or an existing dependency does not serve. The 30-day floor does not apply to a security fix that names the advisory. Each language file names the tool or setting that enforces the age floor where one exists | P-7 | [ci] dependency diff check; [review] R-T5 |
| GEN-19 | An agent session must not add, extend or renew an entry in `lint-suppressions.yaml`, loosen a baseline configuration, or add to a test-exclusion list on its own. Each such change needs the approval of the repository owner (not the `owner` field of an entry) of a one-paragraph summary: rule, scope, reason, expiry. In v0.4.0 the approval is checked from the gate's report, not from the diff: the project's own gate must list each such change in its output for the owner (§6). The gate does not block the change | P-10 | [ci] gate-weakening report; [review] R-T6a |
| GEN-20 | A script or tool must be written in the language its kind requires. This rule covers scripts and tools, not the language of a product's own code. (a) Code that runs on a customer site or target host must be Go, built as one static binary with `CGO_ENABLED=0` unless a package on the allow-list of GO-SAF-2 needs cgo, except that a product written in Rust may write its own host tools in Rust under (f). This list of such code is closed: installers, updaters, maintenance tools, setup tools, health tools, diagnostics tools, and any other program a release ships to run on a host. (a) applies over (c), so a Python project's installer is Go (a Rust product's own installer is Go or, under (f), Rust); the shell forms of (d) are the only other language allowed there. (b) Build, release, packaging, code-generation and CI glue must be Go, except a job that depends on a library that exists only for Python; the project profile names that job and the library; a product written in Rust may write its own build code (`build.rs`, `xtask`) in Rust under (f). (c) Python may be used only for: tooling inside a Python project, test harnesses, data, ML and research work, and a build, release, packaging, code-generation or CI job that depends on a library that exists only for Python; the project profile names this Python scope. (d) Shell may be used only for: (1) a packaging-format maintainer script at the format's standard path: for Debian, `debian/<package>.<script>` or `debian/<script>` with `<script>` one of `preinst`, `postinst`, `prerm` or `postrm` ([policy chapter 6](https://www.debian.org/doc/debian-policy/ch-maintainerscripts.html) on 2026-11-01); for RPM, the `%pre`, `%post`, `%preun` and `%postun` sections of the spec file ([rpm-spec(5)](https://rpm-software-management.github.io/rpm/man/rpm-spec.5) on 2026-11-01); for another packaging format, the maintainer script the project profile names at its standard path; (2) a container entrypoint, which is the file that a committed Dockerfile or Containerfile names in `ENTRYPOINT` or `CMD`: outside `main` it holds only the header of SH-PRE-1, constants declared with `readonly`, function definitions and the final line `main "$@"` (SH-MOD-2); the body of `main` and of every other function in the file holds only `export`, `cd`, `umask`, `mkdir` (SH-SAF-6), `ulimit` and the reading of files into variables, and the last command of `main` is `exec` of a literal program name. The arguments of that program may include `"$@"` (SH-SAF-3 bans an expanded command name, not expanded arguments); (3) the program-launcher form of SH-MOD-1; (4) glue written inline in a CI workflow `run:` step, a Makefile recipe, a Dockerfile `RUN` instruction or a `package.json` script, when each such step, recipe, instruction or script is at most 5 lines of commands that only start programs (no `if`, `case`, loop or function); a longer one is Go, or Python under (c). SH-SAF-3 (indirect execution) and SH-SAF-6 (destructive operations) also apply to this inline glue, and the scan applies their checks to it. Any other job that shell would do is written in Go under (a) and (b), or in Python under (c). (e) A repository whose tooling is already in another language may keep it, listed in the project profile by file or directory path with the release tag of the listing. The limit is cumulative: it is reached when the lines replaced since that tag, counted against the file as it stood at the tag, are more than half of its lines; a change is not counted alone, and splitting a file does not reset the count. A new file under a listed directory is covered by the listing. Past the limit the replacement is written in the language that (a) to (d) require. (f) A product written in Rust is a product whose project profile names Rust as its language and names its Cargo workspace, and every executable the product ships is built from that workspace. Such a product may write its own host tools in Rust, which are installers, updaters, maintenance tools, setup tools, health tools and diagnostics tools (any other program that a release ships to run on a host stays Go under (a)), and its own build code in Rust, which is `build.rs` and an `xtask` binary; `xtask` may do the product's own release, packaging, code-generation and CI glue under (b), and the workspace boundaries script is an `xtask` command or a test of the workspace. Four conditions all hold: (1) each host tool and `xtask` is an additional binary in the product's Cargo workspace (`build.rs` belongs to the package it builds) and reuses the product's crates for configuration, paths, version and manifest types, service names, signature verification and the status client, a tool that duplicates any of them is a finding, and each shared crate a tool reuses offers a surface that needs no async runtime (behind a Cargo feature where the service's surface is async); (2) it is synchronous: for a host-tool package and for the `xtask` package, `cargo tree -p <package> -e normal,build --target all -f "{p} {f}"` shows neither a tokio package with the feature `rt` or `rt-multi-thread` enabled nor any of `async-std`, `smol`, `async-executor`, `glommio` or `monoio`; for the `build.rs` of any other package the check covers only its build dependencies: `cargo tree -p <package> -e build --target all` lists them (with `-e build` alone the tree stops at each build dependency), and each one is checked with the command above as its own `-p` root ([cargo tree](https://doc.rust-lang.org/cargo/commands/cargo-tree.html) on 2026-11-01); a tool or `build.rs` calls no async executor and no `block_on` wrapper (R-9i); where it needs HTTP it uses `ureq` or an equivalent blocking client that has no async runtime, and `reqwest::blocking` fails this condition because it starts a runtime; a tool that installs or updates the product or itself keeps the last good version and rolls back on a failed update; (3) it meets every rule of the Rust coding guidelines, including the platform floor of GEN-21 and the ban on `unsafe` (service control goes through a maintained service crate; a direct Win32 call goes through the FFI exception route of those guidelines); (4) it is not shared: the project profile names, for each Rust host tool, the releases that ship it, and a tool that a release of another product ships, including a product in another language (for example a fleet-wide updater), is shared and stays Go under (a). A statement in the project profile that widens a scope of this rule (the exception of (b), the Python scope of (c), a packaging format of (d), a listing under (e), the Rust language and workspace statement and the shipping releases of a Rust host tool under (f)) is a gate-weakening change under GEN-19: the repository owner approves it and the project's own gate lists it | P-6 | [ci] script-language scan, a project-side check that v0.4.0 does not ship: it fails on a new `*.sh`, `*.bash` or shebang-shell file outside the forms of (d), on a new `*.py` file in a repository whose profile names no Python scope, on an entrypoint or maintainer script that breaks the closed forms of (d)(1) and (d)(2), and on an inline step, recipe, instruction or script over the limit of (d)(4) or that breaks SH-SAF-3 or SH-SAF-6, and on a Rust host tool or build-code package of a Rust product that fails the `cargo tree` check of (f)(2) (for a host-tool package and the `xtask` package, the whole tree; for another package's `build.rs`, only its build dependencies); [review] R-9i |
| GEN-21 | Every binary that a release ships must run on the platform floor stated after this table, and must be built so that it needs no system library, kernel feature or CPU instruction newer than the floor provides. A project profile may raise the floor. Lowering the floor, or a release binary that cannot meet it, is a gate-weakening change under GEN-19 (the repository owner approves it and the project's own gate lists it). A tool or toolchain upgrade whose release notes or documented minimums drop support for any platform of the floor must not be adopted. Each language file that builds release binaries has one row that says how its binaries meet the floor | P-5 | [ci] each release binary is started (its version or self-test command) in the floor test images, each pinned under GEN-12: for Linux a RHEL 8-family container and `debian:bullseye`, both of the binary's own CPU architecture (they test the C library and the loader, not the kernel); for Windows `mcr.microsoft.com/windows/servercore:ltsc2019` with Hyper-V isolation, or a virtual machine running Windows Server 2019 ([container version compatibility](https://learn.microsoft.com/en-us/virtualization/windowscontainers/deploy-containers/version-compatibility) on 2026-11-01: an image of Windows Server 2019 runs on a newer host only with Hyper-V isolation). The kernel floor is decided by checking the documented minimum kernel of each toolchain at every toolchain change; no test runs a virtual machine with the floor kernel. The CPU level is decided by the build settings that the language rows name, because the test hosts run newer CPUs than the floor; [review] R-9j |

**Platform floor (GEN-21).** Last reviewed 2026-11-01.

- Linux, x86-64 and arm64: glibc 2.28 or later and kernel 4.18 or later (the RHEL 8 family; the floor also covers Ubuntu 20.04 and Debian 11).
- Windows: Windows 11 (a build that Microsoft still services), Windows 10 Enterprise LTSC 2019, Windows 10 IoT Enterprise LTSC 2021, and Windows Server 2019 (build 17763) or later. Ordinary Windows 10 is outside the floor.
- CPU: x86-64-v1 (the original 64-bit baseline) and ARMv8.0-A. An instruction beyond these may be used only behind run-time detection.
- Next review: due before any toolchain in use raises its own minimum above these values. The first known case is Node 27, whose documented minimum is glibc 2.34 ([BUILDING.md](https://github.com/nodejs/node/blob/main/BUILDING.md) on 2026-11-01). The date above changes at each review.

## 5. Adopting these guidelines in a project

1. Pin a tagged version of this repository (`vMAJOR.MINOR.PATCH`) in the project's coding-guide document.
2. Copy or extend the baseline files of [`configs/`](../configs/). A project may tighten a rule; it must not loosen one without a suppression-file entry.
3. Add project rules in a project profile that cites the rule it extends (for example "extends GO-PRE-7"). A project rule must not restate a rule from here.
4. A project must not renumber or reword a rule ID from here.

## 6. Exceptions and suppressions

A rule that a piece of code cannot meet must be an entry in `lint-suppressions.yaml` at the repository root. Each entry has: the path; either `linter:` (the tool) with `rule:` (the tool's rule name) or, for a guideline rule that no linter checks, `guideline:` with that rule's ID; an owner; a reason that cites a tracked ID; and an expiry date. The `owner` field names the role accountable for removing the entry (in this repository, the repository owner); the field is not the approval of the entry, which GEN-19 requires separately. The expiry must be at most 12 months after the date the entry is added or renewed. A renewal, like an addition, needs the repository owner's approval (GEN-19).

CI must fail on an expired entry, and on an unused `linter:` entry. The unused-entry check does not apply to a `guideline:` entry; the verifier session checks that the code at `path` still needs it (rubric question R-T6b). Only the repository owner approves an added or renewed entry; an author never adds one to get green (GEN-19). In v0.4.0 the gate does not block an entry. In a project, the project's own gate must list every added, extended or renewed entry, loosened baseline setting and test exclusion in its output for the owner; the scanner for this is not shipped in v0.4.0.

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

Each question has a stable ID that rules and verifier findings cite (`[review] R-4`). For each changed file the verifier session answers, in its report, every question that applies to the change, and fails the change on a "no". An unanswered question counts as "no". Each question is phrased so that "no" names a defect, and its evidence comes from the diff, the repository, the brief or the gate's output. A question about something the change does not contain (no concurrent task, no new dependency) is answered "yes: none in the change", naming the files or lines checked. A question with lettered sub-questions is "yes" only when every sub-question is "yes". An ID is never reused or renumbered; a new question takes the next free number in its block, and only when no existing question covers the rule. The general block holds at most 25 top-level questions; further distinctions are lettered sub-questions.

### 7.1 General questions (every change)

| Id | Question | Rules |
|---|---|---|
| R-1 | Does every name match the glossary and the contract, with no new synonym? | P-6, GEN-1 |
| R-1a | Does every name the change adds or renames come from the project glossary or its contract types, and is each concept that already has a name used under that name only? | GEN-1 |
| R-1b | Is no unit the change adds or renames named `util`, `common`, `helpers`, `misc` or `manager`? | GEN-1 |
| R-1c | Is every package or module the change adds or renames named in the form its language file gives (in Go: singular, lower case, no underscores, for what it provides)? | P-6 |
| R-2 | Is each comment on the GEN-5 list, consistent with the code, and not replaceable by a name, a type, a named constant or an extracted function, so that with every comment except contracts removed a reader still knows what each changed function does? | P-12, GEN-5, GEN-6, GEN-13 |
| R-2a | Is each comment the change adds or edits one of the kinds GEN-5 lists? | GEN-5 |
| R-2b | Does every comment beside changed code agree with the code after the change? | GEN-6 |
| R-2c | Is every comment in the change one that no name, type, named constant or extracted function could replace? | GEN-5, GEN-13 |
| R-2d | With every comment except contracts removed, do the name, signature and types of each changed function state what it does? | P-12, GEN-13 |
| R-2e | Does every function, method, variable, parameter and field name the change adds or renames state purpose or meaning rather than type or implementation, with a single letter only for a loop index, a short lambda parameter or where the language file allows it? | GEN-13 |
| R-3 | Does every concurrent task have an owner, a stop condition and a join, and every queue a bound and a full policy? | P-1, P-2, P-3 |
| R-3a | Does every concurrent task the change starts (goroutine, thread, promise, async task, subprocess) have an owner, a stop condition and a join? | P-1, P-3 |
| R-3b | Does every queue the change adds or changes have a numeric bound and a stated full policy? | P-2 |
| R-3c | Does every call the change makes across a process boundary carry a deadline? | P-2, SEC-13 |
| R-3d | Does every function the change adds or changes return only after the concurrent tasks it started have stopped, except a constructor whose type's close or stop method joins them, or a function whose contract states it runs in the background and returns a handle to stop and join it? | P-3 |
| R-3e | Is every channel, queue or stream the change closes closed only by its sending owner, never by a receiver? | P-1 |
| R-3f | Does no code in the change depend on the order in which the runtime picks among events that are ready together (Go `select` cases), with any priority taken by a separate check first? | P-5 |
| R-3g | Is every piece of shared mutable state the change adds or changes guarded by one mutex per invariant, locked through the scoped form its language file names (C++: `std::scoped_lock`, CPP-PRE-7), with atomics used only for counters and flags? | P-1, P-3 |
| R-3h | Does every async function or method the change adds or changes that its language file requires to be cancellable (TypeScript: TS-PRE-6) take a cancellation signal and pass it to every call it awaits that accepts one, and is every listener, timer and subscription the change adds removed when its owner is disposed? | P-1, P-3 |
| R-4 | Is ownership of every shared buffer and handle stated, and every temporary file removed? | P-1 |
| R-4a | Is every buffer the change passes to foreign code that keeps it after the call pinned or copied for as long as the foreign code holds it? | P-1 |
| R-4b | Does every receiver of a buffer or slice the change passes treat it as read-only unless its type says otherwise, and is every view of a buffer that will grow clipped or copied so it cannot overwrite its parent? | P-1 |
| R-4c | Is every buffer the change returns to a pool reset first and never used again by the code that returned it? | P-1 |
| R-4d | Does every holder that keeps a shared buffer past the call that gave it take a counted reference and release it on every path, with an invariant comment on the owning type? | P-1 |
| R-4e | Does every view the change adds or changes (C++: `std::span`, `std::string_view`, iterator, reference) live no longer than its owner, sit in no data member, and bind to no temporary that is destroyed before the view's last use? | P-1 |
| R-4f | Is every handle the change acquires from a third-party or C API owned, from the call that acquires it, by the wrapper form its language file names (C++: CPP-MOD-3)? | P-1 |
| R-4g | Is every temporary file or directory the change adds created through the API its language file names (shell: `mktemp`, SH-PRE-4) and removed on every exit path, including exit on a signal? | P-1 |
| R-5 | Is every failure checked, and every error at a public boundary typed and mapped to a reason code, with no internal detail leaked? | P-4 |
| R-5a | Is every error the change returns across a public boundary a typed value mapped to a stable reason code? | P-4 |
| R-5b | Does every error returned to a client carry a status and a stable reason code, and no internal message, path or stack? | P-4, SEC-10 |
| R-5c | Is every error the change returns to a client built by the one error-mapping layer of its server (interceptor or middleware), never by a handler? | P-4, SEC-10 |
| R-5d | Does every command the change adds or changes whose failure the error-exit setting of its language does not stop (shell: in an `if` or `while` condition, after `!`, in a non-final command of an `&&` or `||` list, in `$(…)` without `inherit_errexit`, SH-PRE-2) have its failure checked explicitly, unless its failure is what the condition tests or a "why" comment beside it states that the code is correct when it fails? | P-4 |
| R-6 | Is every log record free of personal data, credentials and secrets? | SEC-8 |
| R-6a | Is every log record, span attribute, baggage entry and runtime label printed in crash traces (Go goroutine labels) that the change adds or edits free of personal data, credentials, secrets and whole requests? | SEC-8, OBS-12 |
| R-6b | Does every type the change adds or changes that holds such a value redact itself when formatted? | SEC-8 |
| R-7 | Is every input from outside the process validated before use, and does each parser have a fuzz target? | P-9 |
| R-7a | Is every input from outside the process (including inbound trace context and baggage) parsed into a typed value and validated before use? | P-9, OBS-12 |
| R-7b | Does each parser the change adds or changes have a fuzz target? | P-9 |
| R-7c | Is every file path the change builds from input cleaned and confined to its root directory, and every file access below a configured directory made through the root-confined file API its language file names (Go `os.Root`)? | P-9, SEC-5 |
| R-7d | Does every decoder of external input the change adds use the strictest decoding its language file names, or state beside the call the exception that rule allows? | P-9 |
| R-7e | Does no command the change adds or changes run code built from a string or a command chosen at run time (shell: `eval`, a `sh -c` or `bash -c` string, `su -c`, an `ssh` remote command, or a command name that is an expansion outside the program-launcher form, SH-SAF-3)? | P-9 |
| R-8 | Does every suppression, golden file and test in the change follow the specification, rather than restate the implementation, and leave nothing behind? | P-5, P-10 |
| R-8a | Is every test the change adds named for the behaviour it checks, in the form its language file gives, with one named case per row of a table test? | P-5 |
| R-8b | Is every golden file the change adds for an output a specification fixes byte for byte, and is it regenerated only by the test's update flag, never edited by hand? | P-5 |
| R-8c | Does every test the change adds or changes pass in any order and leave no global listener, timer, mock, stubbed global or environment variable behind? | P-5 |
| R-8d | Does every test the change adds or changes create its temporary files and directories only through the API or fixture its language file names (Python: `tempfile` or `tmp_path`, PY-TST-3), inside the test's own directory, never at a fixed path? | P-5 |
| R-8e | Does every script the change adds or changes that changes a host, as its language file defines it (shell: SH-TST-1), have a dry-run mode that prints each change instead of making it, or a test that runs it in a disposable container? | P-5 |
| R-9 | Can each changed unit be built and tested without the units that depend on it, does it import only what is allowed, and does importing it do no work? | P-6, P-7, P-8 |
| R-9a | Can each changed unit be built and tested without the units that depend on it? | P-6 |
| R-9b | Does each changed unit import only what the project's allowed-import check permits? | P-7 |
| R-9c | Does every package and file the change adds sit where the layout rule of its language file puts it, and is every generated file only regenerated, never edited by hand? | P-7 |
| R-9d | Is every module or package the change adds as a separately versioned unit justified by one of the reasons its language file lists, with the numbers that rule asks for? | P-6 |
| R-9e | Does every dependency the change adds or changes enable only the features the project uses, and is every statement in the change that the project uses all default features of a dependency true for the code that calls it (C++: CPP-TOOL-4)? | P-7 |
| R-9f | Does every module the change adds or changes do no I/O, network access, global configuration or logging setup when it is imported, with its work started only from the entry point its language file names (Python: `main()` under `if __name__ == "__main__":`, PY-MOD-2)? | P-8, GEN-4 |
| R-9g | Does every script the change adds or changes hold only the entry point over package code that its language file allows (Python: imports, constants, `main()` and the `__main__` guard, with `main()` only reading arguments, configuration and environment, setting up logging, calling package functions and returning the exit code, PY-MOD-1)? | P-6 |
| R-9h | Is every script the change adds or changes written in the language and for the interpreter its language file requires for its length, structure and target hosts (shell: Go, or Python where GEN-20 allows it, for a script that must run on Windows, SH-MOD-1; `#!/bin/sh` only where Bash is absent, SH-PRE-1)? | P-6 |
| R-9i | Is every script or tool the change adds or changes written in the language GEN-20 requires for its kind (code that runs on a customer site or target host in Go, even in a Python project, or in Rust for a Rust product's own host tools under GEN-20 (f); build, release, packaging, code-generation and CI glue in Go, or in Rust for a Rust product's own build code under GEN-20 (f), except a job that the project profile names with the Python-only library it depends on; Python only inside the scope the project profile names; shell only in the forms of GEN-20 (d), with inline glue of at most 5 lines per step, recipe, instruction or script that only start programs, with no `if`, `case`, loop or function, and that break neither SH-SAF-3 nor SH-SAF-6), and, for a tool in another language that the change edits, is it listed in the project profile under GEN-20 (e) with its release tag, with the lines replaced since that tag at most half of the file as it stood then? For a host tool or build code that the change adds or changes in Rust, does the project profile name Rust as the product's language and its Cargo workspace, with every executable of the product built from it, and do all four conditions of GEN-20 (f) hold: the tool is one of the six host-tool kinds or build code (`build.rs`, `xtask`), an additional binary of the workspace (except `build.rs`) that reuses its crates for configuration, paths, version and manifest types, service names, signature verification and the status client with no duplicate of any of them and with no async runtime in the surface it reuses; synchronous, with no async executor, including a `block_on` wrapper, and a blocking HTTP client such as `ureq` (not `reqwest::blocking`); keeping the last good version and rolling back on a failed update where it installs or updates the product or itself; meeting every Rust rule, the platform floor of GEN-21 and the ban on `unsafe`; and named in the profile with the releases that ship it, none of them another product's release? Is every profile statement the change adds that widens a GEN-20 scope in the gate's report for the repository owner (GEN-19)? | P-6, GEN-20 |
| R-9j | Does every release binary the change adds, and every release binary whose build settings or toolchain the change alters, meet the platform floor of GEN-21: built with the settings that the floor row of its language file names (Go: GO-TOOL-7; C++: CPP-TOOL-7; TypeScript: TS-TOOL-7; Python: PY-TOOL-6), needing no glibc, kernel, Windows version or CPU instruction above the floor, and, when the change alters a toolchain or a Node line, is the documented minimum of the new version quoted in the change and at or below the floor? | GEN-21 |
| R-10 | Do time, randomness and environment enter through injected dependencies, so the tests never sleep? | P-5 |
| R-10a | Does every test the change adds or changes that runs network code inside a fake-clock bubble use the in-memory test server its language file names, and every deterministic crypto test the test-random hook it names (Go: GO-TST-8)? | P-5 |
| R-11 | Can an operator see from logs, metrics and traces alone what the change does, when it fails (by reason code) and how full its bounds are, with every label from a closed set and no per-item logging on a hot path? | P-11 |
| R-11a | Does each request type or operation the change adds or changes in a service export latency, traffic, errors and saturation, with errors labelled by reason code, never by message? | OBS-8 |
| R-11b | Does each queue, pool and buffer the change adds or changes export its depth, its capacity and a counter for each full-policy action, and each task scope its in-flight count? | P-2, P-3, OBS-9 |
| R-11c | Does every metric label value the change adds come from a closed set, with no identifier (user, request, session, device, file path, raw URL, error message) as a value? | OBS-10 |
| R-11d | Does every per-item path the change adds or changes (frame, packet, row) count instead of logging, log a state change once or at a bounded rate, and export through a bounded queue that drops with a counter and never blocks the work? | OBS-18 |
| R-11e | Is every log event name and key, metric name, unit and label, span name and reason code the change adds or renames listed in the telemetry schema, and does every rename or removal follow the project's API versioning? | OBS-1 |
| R-11f | Do the names and units the change adds follow the OpenTelemetry semantic conventions where one exists, in SI base units, with durations as histograms and counters that only increase? | OBS-3 |
| R-11g | Does every log record the change adds or changes use the level whose fixed meaning OBS-5 gives for its event, with rejected client input never at ERROR? | OBS-5 |
| R-11h | Is every error the change handles logged once, by the code that stops propagating it, and never by code that returns it? | OBS-6 |
| R-11i | Does every process boundary the change adds (RPC, HTTP, message queue) carry W3C Trace Context injected and extracted by the transport layer, not by a handler? | OBS-11 |
| R-11j | Does each program whose start the change adds or changes emit one INFO start record, a build-information metric with its version, commit and toolchain version, and its effective configuration with secrets redacted? | OBS-15 |
| R-11k | Does each program whose start the change adds or changes export its language runtime's metrics (task or thread count, heap, garbage-collection pauses)? | P-11 |
| R-11l | Does every library or plugin unit the change adds or changes write nothing to stdout or stderr, choose no logging or telemetry backend, and log and count only through the interface its host passes in? | P-8, OBS-2, OBS-4 |
| R-11m | Does each program or page whose start the change adds or changes report every uncaught error and unhandled rejection once, through its telemetry module, with a reason code (TypeScript: TS-PRE-10)? | OBS-6 |
| R-11n | Does every outgoing request the change adds or changes send trace headers (`traceparent`, `tracestate`, `baggage`) only to the project's own origins that its telemetry module lists, never to a third party (TypeScript: TS-SAF-4)? | OBS-11, OBS-12 |
| R-11o | Does every script the change adds or changes write diagnostics only through the one log function its language file names, to stderr, with stdout carrying only data output, exit non-zero on every failure and document every exit code other than 0 and 1 (shell: SH-PRE-7)? | P-11, OBS-5 |
| R-12 | Does the change use only vetted cryptography, keep secrets off command lines, keep debug access off the public listener and serve pages under the Content Security Policy its language file defines? | P-9 |
| R-12a | Does every cryptographic primitive, mode and padding in the change come from a vetted library, and every security-relevant random value from a CSPRNG? | SEC-3 |
| R-12b | Is every debug or profiling endpoint the change adds or changes (profiler, variable dump, admin handler) served on a separate listener bound to loopback or behind authentication, never on the public listener? | OBS-16 |
| R-12c | Is every page the change adds or changes served under the Content Security Policy its language file defines (TypeScript: TS-SAF-1)? | P-9 |
| R-12d | Does every secret the change passes to another program reach it through a file descriptor, standard input or a file with mode 0600, never through a command-line argument or a trace of the commands run (shell: `set -x`, SH-SAF-4)? | P-1, SEC-7 |
| R-13 | Is every exported API the change adds or changes a stable, narrow contract, with its public names declared and its data carriers in the form its language file names? | P-4, P-7 |
| R-13a | Is the zero or default value of every exported type the change adds ready to use, or impossible to obtain outside its package? | P-4 |
| R-13b | Does every change to an exported API within a major version only add (no removed or changed signature, no method added to an interface others implement), with each replaced identifier marked deprecated as its language file requires? | P-7 |
| R-13c | Is every type parameter the change adds used by code that would otherwise repeat for two or more types, with an interface used where behaviour differs? | P-6 |
| R-13d | Does every iterator the change adds stop when its consumer stops, is every pull iterator's stop called on every path, and does every container that exposes its elements use the iterator form its language file names? | P-1 |
| R-13e | Does the doc comment of every exported identifier the change adds or changes state its purpose, and also its preconditions, errors returned, concurrency safety and zero value wherever the identifier has them? | P-7 |
| R-13f | Does every interface the change adds declare only the methods that the package declaring it calls? | P-7 |
| R-13g | Does every public header or exported API the change adds or changes leave out every type of a third-party or C API that the unit wraps? | P-7 |
| R-13h | Does every module the change adds or changes declare its public API in the form its language file names (Python: `__all__`, or a leading underscore on every private name, PY-MOD-4)? | P-7 |
| R-13i | Is every data carrier the change adds or changes (a class whose methods, other than its initialisers, alternate constructors and validation of its fields, only read its fields) declared in the form its language file names (Python: `@dataclass(frozen=True, slots=True)`, or `@dataclass(slots=True)` when its instances must change after construction, PY-STY-4)? | P-4 |
| R-14 | Does every write path the change adds or changes batch its writes as the batching rule of its language file requires (Go: GO-PRE-21) and flush or sync only at the durability points the design states? | P-5 |
| R-15 | Does every per-item path the change adds or changes in a unit the project marks hot meet the hot-path rules of its language file: no per-item allocation, no boxing of values into interface or `any` types, no deferred call inside the per-item loop, no map key built per item, and calls between hot units through concrete types? | P-2 |
| R-16 | Does every contract (`.proto` file) the change adds or changes keep its numbers, names and meanings stable within its major version, and state its roles, errors, times, enums, secrets and RPC behaviour in the forms the protobuf file names? | P-4, P-7 |
| R-16a | Is every message the change adds or changes in a contract used either on the wire or in storage, never both? | PB-MOD-3 |
| R-16b | Does every field or enum value the change deletes from a contract have its number and name `reserved` in the same change, and does the change reuse no number or name that its message or enum used or reserved before? | PB-PRE-2 |
| R-16c | Does every field and enum value the change adds or changes in a package of an already released major version keep the name, type, cardinality, `oneof`, default and meaning it had in that release, with any such change made in a new `v<N+1>` package? | PB-PRE-3 |
| R-16d | Does every enum the change adds or changes start with `<ENUM>_UNSPECIFIED = 0` and say in its comment whether its set of values is frozen, and is every state field the change adds or changes that may gain values an enum, not a `bool`? | PB-PRE-4, PB-PRE-5 |
| R-16e | Does every error return the change adds or changes in a contract's server carry a status code and a `google.rpc.ErrorInfo` detail whose `reason` is listed in the contract's error registry (UPPER_SNAKE_CASE, at most 63 characters) and whose `domain` names the service, never free text? | PB-PRE-6, PB-PRE-9 |
| R-16f | Does the leading comment of every RPC the change adds or changes state its deadline expectation and whether it is safe to retry? | PB-PRE-7 |
| R-16g | Does no message the change adds or changes carry trace context or a correlation identifier as a field, under any name? | PB-PRE-10 |
| R-16h | Is every time and duration field the change adds or changes a `google.protobuf.Timestamp` or `google.protobuf.Duration`, under any name? | PB-SAF-2 |
| R-16i | Is no secret a field of a message the change adds or changes that is logged, stored or returned to a client? | PB-SAF-3, SEC-7 |
| R-16j | Does no code the change adds or changes compare or hash serialised protobuf bytes to decide identity? | PB-SAF-4 |
| R-16k | Does every `.proto` file the change adds or changes declare `syntax = "proto3"`, or the latest edition where the project profile records, with a link to each generator's documentation, that every generator pinned in `buf.gen.yaml` supports it? | PB-STY-3 |
| R-16l | Does every RPC the change adds or changes that returns data a caller may delete or overwrite on say so in its leading comment, and carry the `result_status` field of PB-PRE-12? | PB-PRE-12, DATA-1 |

### 7.2 Destructive code (R-D)

These questions apply to every change in a unit listed under DATA-10, and to every destructive operation a change adds or changes outside such a unit; R-D10 applies to every change. Terms are those of the [data-safety coding guidelines](data-safety-coding-guidelines.md) §2: a deletion is classified by what its selection depends on, not by its name. For each "yes" the verifier session gives `path:line` evidence in its report: the line of the read, check, bound, test or statement that makes it true. A "yes: none in the change" names the files or lines checked.

| Id | Question | Rules |
|---|---|---|
| R-D1 | Does every read whose result can lead to a destructive operation tell failure apart from absence? | DATA-1 |
| R-D1a | Does each such read in the change return a result that tells apart complete, empty, partial and failed? | DATA-1 |
| R-D1b | Is no failed, timed-out or partial result of such a read turned into empty, zero or a default value, except a last good reading or last good parameters used within the bound that R-D3d checks, or built-in default parameters that R-D3e checks? | DATA-1 |
| R-D1c | Is every result of such a read in the change used, with none discarded through `std::ignore`, a cast or an unused variable, and, where its language file names such a setting, is its type listed in the checked-return-types setting it names (C++: CPP-PRE-11)? | DATA-1 |
| R-D2 | Is every inferred deletion authorised by complete evidence? | DATA-2 |
| R-D2a | Is every deletion in the change whose selection depends on the content or the absence of data in another source treated as an inferred deletion, whatever it is called (orphan cleanup, reconcile, rollback), and is no data whose only other copy is that authority treated as derived data? | DATA-2 |
| R-D2b | For each inferred deletion, is the evidence that authorises it either a complete, successful read of the authority in the same cycle (every page read to its end, no error, no timeout) or an explicit record of the deletion (a tombstone or delete log), and never absence from a read alone? | DATA-2 |
| R-D2c | For each inferred deletion, is there a test where the authorising read fails, times out or returns partial and nothing is deleted? | DATA-2, DATA-8 |
| R-D2d | Does each inferred deletion verify on every cycle that it read the intended authority (its stated identity, such as a cluster or database ID, and, where the store has one, its generation or epoch), read from a consistent snapshot or through a cursor stable under concurrent writes, and treat a read that fails either check as failed under DATA-1? | DATA-2, DATA-1 |
| R-D3 | Does every policy deletion follow a named rule with checked parameters? | DATA-3 |
| R-D3a | Does each policy deletion select only on attributes of the local data or store (age, size, count, local free space, retention period), and is its rule named in configuration, the project profile or a design document in the repository? | DATA-3 |
| R-D3b | Does each policy deletion select only what its rule selects, oldest or lowest-priority first? | DATA-3 |
| R-D3c | Is each parameter of the rule read from configuration (local or central) checked against a stated valid range where it is read, and is a value outside the range handled as a failed read under DATA-1? | DATA-3, DATA-1 |
| R-D3d | Where a policy deletion acts on a last good reading or last good parameters, is the bound of time or attempts stated and enforced in code, and is the reason written beside the code? | DATA-3 |
| R-D3e | Where a parameter read of a policy deletion fails and no last good parameters exist (the first start), or its bound on stale input has expired, does it use only built-in default parameters that are checked against the same valid range and stated in the project profile or a design document in the repository as its last good parameters, and otherwise follow its DATA-11 failure direction? | DATA-3, DATA-11 |
| R-D3f | Does each policy deletion treat as a failed read a clock reading earlier than the last good reading or more than the stated skew ahead of it (the last good reading plus the time elapsed since it on a monotonic clock), and a free-space reading whose device or mount identity is not that of the configured filesystem? | DATA-3, DATA-1 |
| R-D4 | Does every destructive step have a per-cycle bound and take the stated action at it? | DATA-4 |
| R-D4a | Does each destructive step have a per-cycle bound (count, fraction or bytes), with a one-shot operation (a migration) counted as one cycle? | DATA-4 |
| R-D4b | Does each inferred deletion, and each destructive operation that is neither a policy nor an inferred deletion (for example deleting segments detected as corrupt), stop, raise an alert and wait for confirmation (a later verified cycle or an operator) when it would exceed its bound? | DATA-4 |
| R-D4c | Does each policy deletion raise an alert, without stopping, when the amount destroyed in a cycle exceeds its stated expected rate (count or bytes per cycle)? | DATA-4 |
| R-D4d | Is each inferred deletion stopped at its bound confirmed only by an operator, or by a later cycle whose authority identity and generation match those of the last good cycle? | DATA-4, DATA-2 |
| R-D5 | Is data that cannot be rebuilt from another named source moved aside (quarantine, conflicts store, trash with its own retention) before it is removed, or does the project profile or a design document in the repository state that its immediate, irreversible removal is intended? | DATA-5 |
| R-D6 | Does a crash at any point leave the data recoverable? | DATA-6 |
| R-D6a | Is each destructive operation of more than one step ordered so that a crash between any two steps leaves the data recoverable or only a harmless leftover that a later pass removes, with the order and the reason stated beside the code? | DATA-6 |
| R-D6b | Is each replacement written in full and made durable (write, flush, sync, rename, sync the directory) before the old copy is removed? | DATA-6 |
| R-D7 | Is every destructive operation counted and every bound hit alerted, without per-item logging? | DATA-7 |
| R-D7a | Is each destructive operation counted by kind, reason and outcome (done, skipped, refused at the bound)? | DATA-7 |
| R-D7b | Does each bound hit raise an alert? | DATA-7 |
| R-D7c | Is logging of destructive operations per batch or per state change, never per item? | DATA-7, OBS-18 |
| R-D8 | Does each destructive path have tests that use fakes to inject each failure DATA-8 lists (the read fails, times out, returns empty, returns partial, a parameter is missing or outside its stated range, the process stops between steps; for an inferred deletion, a read of another authority, writes during the read and a confirmation from a cycle of another identity or generation; for a policy deletion, a failed parameter read on the first start, an implausible clock reading and a free-space reading from another filesystem), each asserting that nothing beyond the policy was destroyed? | DATA-8 |
| R-D9 | Did mutation testing run on the changed units listed under DATA-10, and is every surviving mutant on a changed line killed by a new test or recorded as equivalent with a one-line reason? | DATA-9, GEN-17 |
| R-D10 | Does every destructive operation the change adds or changes sit in a unit named for that purpose and listed in the "Critical paths" table of the project profile against CA-6? | DATA-10 |
| R-D10a | Does every deletion the change treats as not destructive delete only a cache or derived data that the code itself rebuilds from a source it names? | DATA-10 |
| R-D10b | Does every destructive operation the change adds or changes in a language whose file keeps destructive operations out of it (shell: SH-SAF-6) act only on a path that resolves, without following a link the script did not create, to a path under one the script created in the same run (from its own `mktemp`, or a directory it created in that run), a file listed in its own package's committed manifest, or a host configuration file the project profile lists as managed by that script; is every manifest entry a path the package installs or its maintainer scripts create, holding no user or recorded data; and is no destructive operation performed on user or recorded data through any program? | DATA-10, DATA-9 |
| R-D11 | Does each unit that both reads an authority and destroys data state its failure direction, is that direction *keep data* unless the unit is a policy deletion within DATA-3 and DATA-4 that states *free space*, and does a *keep data* unit do nothing and alert on a failed, timed-out, partial or out-of-range read? | DATA-11, SEC-9 |

### 7.3 Test and gate integrity (R-T)

These questions apply to every change.

| Id | Question | Rules |
|---|---|---|
| R-T1 | Does every test the change disables, skips or excludes from the run (skip call or marker, `DISABLED_` prefix, build tag, filter) carry a condition in code for a platform the test cannot run on (GEN-11) and a reason that cites a tracked ID? | GEN-14 |
| R-T2 | Does every test the change adds or edits assert something its unit controls, other than only that no error or panic occurred when the function cannot fail? | GEN-15 |
| R-T3 | Is every removed assertion, widened tolerance, changed expected value and regenerated golden file in the change listed in the verifier report with the brief item that names the behaviour change requiring it? | GEN-16 |
| R-T4 | For each unit listed under critical paths that the change touches, did mutation testing run with the tool the language file names, and is every surviving mutant on a changed line killed by a new test or recorded as equivalent with a one-line reason? | GEN-17 |
| R-T5 | Does every new direct dependency pass the vetting of GEN-18? | GEN-18 |
| R-T5a | Does each new direct dependency exist on its official registry under the exact name used? | GEN-18 |
| R-T5b | Was each new direct dependency published at least 30 days before it is added, or does the change name the security advisory it fixes? | GEN-18 |
| R-T5c | Is the licence of each new direct dependency on the project's allow list? | GEN-18 |
| R-T5d | Does the change give, for each new direct dependency, a one-line reason why the standard library or an existing dependency does not serve? | GEN-18 |
| R-T5e | Does every download the change adds of anything a script runs or installs name an exact version (a tag, a version number or a commit hash), never a branch, `latest` or no version, and is a download without a version in its URL checked against a committed checksum before it runs (shell: SH-TOOL-3)? | GEN-18, GEN-12 |
| R-T6 | Is every change that weakens a gate, and every tool version change that a language file treats as a baseline change, reported for approval, and every rule-based suppression still needed? | GEN-19 |
| R-T6a | Does every entry the change adds, extends or renews in `lint-suppressions.yaml`, every baseline setting it loosens and every test exclusion it adds appear in the gate's report for the repository owner, with a one-paragraph summary (rule, scope, reason, expiry)? | GEN-19 |
| R-T6b | For every `guideline:` entry in `lint-suppressions.yaml` whose path the change touches, does the code at that path still break the named rule (§6)? | GEN-19 |
| R-T6c | Does every tool version change in the change that its language file treats as a baseline change under GEN-19 (TypeScript: the typescript-eslint pin, TS-TOOL-3) appear in the gate's report for the repository owner, with a one-paragraph summary (tool, old and new version, reason)? | GEN-19 |

## 8. Versioning of this repository

- A rule ID is never reused or renumbered. A withdrawn rule keeps its ID, and its rule text begins with "Withdrawn in vX.Y.Z: <reason>"; the self-check treats a rule as withdrawn only when its text begins so.
- A new rule or a stricter rule is a MINOR version. A wording fix is a PATCH version. Removing or loosening a rule is a MAJOR version.
- A deleted, withdrawn or weakened rule needs a MAJOR version, a CHANGELOG entry that names the rule and the reason, and the repository owner's approval; in v0.4.0 the owner gives it by reviewing the gate-weakening report before the release. A weakened rule is a row whose [lint] enforcer becomes [review], whose limit gets looser, or whose "must" becomes "should".
- Every change is recorded in [CHANGELOG.md](../CHANGELOG.md).
