# Rust guidelines and the platform floor (v1.0.0) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Release v1.0.0 of the coding guidelines: a Rust guideline file with baselines, the platform-floor rule GEN-21 with rows in every language that ships binaries, and GEN-20 widened for Rust products.

**Architecture:** The self-check learns the `RS` prefix first, so every later document task is gated by it. GEN-20, GEN-21 and the version bump land early, so the gate-weakening report's release check (MAJOR version plus CHANGELOG mention) is satisfied for the one approved loosening. The Rust file is written in three tasks, each adding sections and their rule-to-enforcer map rows; the release task dates everything.

**Tech Stack:** Markdown guideline files; Python 3.12+ stdlib self-check (`tools/guidelines_check`); Rust toolchain, Cargo, clippy, rustfmt, cargo-deny and friends run only in scratch locations to verify baselines; Git.

**Spec:** `docs/design/rust-and-platform-floor-design.md`

## Global Constraints

- Release **v1.0.0** (MAJOR because GEN-20 is widened, owner-approved 2026-11-01). Until Task 7 every version line reads `**Version:** 1.0.0 (unreleased)` and the CHANGELOG's top section is `## 1.0.0 (unreleased)`; Task 7 replaces "(unreleased)" with the release date.
- The only loosening is GEN-20 (§7.3 of the design). Every other change adds or tightens. The gate-weakening report against v0.4.0 must show no `deleted`, `withdrawn` or `enforcer-weakened` entry for any rule other than what GEN-20's change produces, and the CHANGELOG 1.0.0 section names GEN-20 and every number-changed rule.
- Tool pins follow R17: the newest stable release published on or before 30 days before the release date (for a 2026-11-01 release: on or before 2026-10-02), newer only for a named security advisory; each pin verified live and cited with a link and "on <date>".
- v0.4.0 conventions: rule rows `| Id | Rule | Principle | Enforcer |` (tools/style tables `| Id | Rule | Enforcer |`); RFC 2119 words only; every "should" has "unless" or "except"; every `[review]` enforcer cites a rubric question; sub-questions say "adds or changes"; the general rubric block stays within 25 top-level questions.
- No AI attribution in any file, commit message or PR; no project, product or customer names in `guidelines/`, `configs/`, `README.md`, `CHANGELOG.md`, `tools/`.
- Running a tool to verify a baseline: only without a global install — scratch directories, `RUSTUP_HOME`/`CARGO_HOME` pointed into a scratch directory, scratch virtual environments. Never edit global git config or install globally.
- Every commit goes through the pre-commit hook (`python -m guidelines_check gate`); never `--no-verify`, never amend; the working tree under gated paths must be clean at commit time.
- Owner decisions to keep verbatim in meaning (design §6): executables only; `unsafe` and FFI forbidden in own crates with an owner-approved exception per native library; panic → orderly stop of the whole agent; rotating log files with size and count limits; fully static musl Linux builds; `rust-toolchain.toml` as the single version source; FFI and glibc-2.28 dynamic-build exception routes; the platform floor values of design §6.

## Review Focus

1. **A version line written `1.0.0 (unreleased)`** must parse as 1.0.0 for the versions check and the release check, so the hook does not block the interim commits. Test in Task 1.
2. **The GEN-20 widening** must be accepted by the release check only with README MAJOR 1 and a CHANGELOG 1.0.0 section naming GEN-20; the same change with README still 0.x must block. Test in Task 1 (fixture), exercised for real in Task 2.
3. **A Cargo member that defines its own `[lints]` table instead of inheriting the workspace table** (the GEN-7 route of design §8.2): Cargo must accept it and reject mixing. Verify with a scratch workspace in Task 4 and record the result in the rule.
4. **Static release builds** (musl with mimalloc; MSVC with `+crt-static`): the `cargo-config.toml` template must build a trivial binary for at least the host-reachable target, and the binary must not need a newer glibc. Verify in Task 4 as far as the scratch environment allows; name what could not be run.
5. **Pins dated after 2026-10-02** would make an adopting project fail its own GEN-18 floor. Every task that pins checks the date; Task 7 re-checks all pins.

---

### Task 1: Self-check learns `RS` and the 1.0.0 interim version

**Files:**
- Modify: `tools/guidelines_check/parse.py` (`RULE_PREFIXES`), `tools/tests/test_parse.py`, `tools/tests/test_checks_basic.py`, `tools/tests/test_weakening.py`

**Interfaces:**
- Produces: `RS` in `parse.RULE_PREFIXES`; no other API change.

- [ ] **Step 1: Failing tests**
  - `test_parse_rules_reads_rust_rows`: a file with `| RS-PRE-1 | … | P-4 | [lint] clippy |` yields a Rule with id `RS-PRE-1`.
  - `test_versions_accepts_unreleased_suffix`: README `**Version:** 1.0.0 (unreleased)` and a guideline with the same line give no `versions` finding; a guideline at `0.4.0` gives one.
  - `test_check_release_allows_loosening_with_major_and_changelog`: base README 0.4.0, head README `1.0.0 (unreleased)`, a rule whose "must" count drops, CHANGELOG top section `## 1.0.0 (unreleased)` naming it → no finding; the same with head README `0.5.0` → one finding.
- [ ] **Step 2: Run** `cd tools && .venv/Scripts/python -m unittest discover -s tests -v` → the new tests fail.
- [ ] **Step 3: Add `"RS"`** to `RULE_PREFIXES`; fix whatever the version and release tests show (expected: nothing beyond the prefix).
- [ ] **Step 4: Run** the suite → PASS; `python -m guidelines_check` → exit 0.
- [ ] **Step 5: Commit** `Self-check: Rust rule prefix`.

### Task 2: Version 1.0.0 (unreleased) and GEN-20 widened

**Files:**
- Modify: every `guidelines/*.md` version line, `README.md` version line, `CHANGELOG.md` (new top section), `guidelines/common-coding-guidelines.md` (GEN-20, rubric R-9i), `guidelines/python-coding-guidelines.md` and `guidelines/shell-coding-guidelines.md` (only where they restate GEN-20's scope), `docs/design/data-safety-and-gate-integrity-audit.md` (GEN-20 row)

**Interfaces:**
- Consumes: Task 1's version parsing.
- Produces: GEN-20 text that later tasks cite (Rust tools allowed for a Rust product).

- [ ] **Step 1:** Set every version line to `**Version:** 1.0.0 (unreleased)`; add `## 1.0.0 (unreleased)` at the top of the CHANGELOG.
- [ ] **Step 2:** Amend GEN-20 (a) and (b) with design §7.3: a Rust product may write its own host tools and its own build code (`build.rs`, `xtask`, the workspace boundaries script) in Rust, with the four conditions of §7.3, each decidable (tools are extra binaries in the product's workspace reusing its crates for configuration, paths, version and manifest types, service names, signature verification and status client — duplication is a finding; synchronous, no async runtime, blocking HTTP client; keep last good version and roll back; all Rust rules apply including no `unsafe`; a tool shared by products in several languages stays Go). Update R-9i to ask the Rust conditions. Keep GEN-20 (e) (this repository's Python tooling) unchanged.
- [ ] **Step 3:** CHANGELOG 1.0.0: "GEN-20 widened (loosening, owner-approved 2026-11-01): a Rust product may write its own host tools and build code in Rust …" with the reason (shared code instead of duplicated, mature Rust self-update and signature crates, one toolchain per product).
- [ ] **Step 4: Verify:** `cd tools && .venv/Scripts/python -m guidelines_check && .venv/Scripts/python -m guidelines_check report --base v0.4.0` → exit 0; any GEN-20 entry in the report is allowed by the release check (MAJOR 1, named in the CHANGELOG).
- [ ] **Step 5: Commit** `Widen GEN-20 for Rust products; start 1.0.0`.

### Task 3: Platform floor (GEN-21) and per-language rows

**Files:**
- Modify: `guidelines/common-coding-guidelines.md` (§4 GEN-21; §7 a general sub-question), `guidelines/go-coding-guidelines.md`, `guidelines/cpp-coding-guidelines.md`, `guidelines/typescript-coding-guidelines.md`, `guidelines/python-coding-guidelines.md` (one row each plus map rows), `configs/go/.golangci.yml` only if a check is added, `CHANGELOG.md`, the audit file

**Interfaces:**
- Produces: `GEN-21` (the Rust row is written in Task 5, citing it).

- [ ] **Step 1:** GEN-21 from design §7.1 with the floor values of design §6 stated once in common §4 with the date last reviewed (2026-11-01) and the review trigger (before any toolchain in use raises its own minimum above the floor; first known: Node 27 needs glibc 2.34). Enforcer: [ci] start every release binary in a RHEL 8-family container, `debian:bullseye` and Windows Server 2019 (`servercore:ltsc2019` with Hyper-V isolation, or a VM); the kernel floor decided by checking each toolchain's documented minimum kernel at every toolchain change; [review] with a new sub-question ("Does every release binary the change adds or whose build the change alters meet the floor of GEN-21 …"). A profile may extend the floor to older platforms (ruling R5); requiring a newer platform than the floor, which drops sites, or a binary that cannot meet it is a gate-weakening change under GEN-19.
- [ ] **Step 2:** One row per file (next free ID in its tools or safety section), content from design §7.2, each claim verified against current toolchain documentation and cited with link and date: Go (`CGO_ENABLED=0`, `GOAMD64=v1`, `GOARM64=v8.0` explicit; Go's own minimum checked at each bump); C++ (glibc-2.28 sysroot or RHEL 8-family build image, explicit `-march`, libstdc++ static or shipped; MSVC target Windows 10 / Server 2016+); TypeScript on Node (the Node line's minimum glibc and Windows checked before adoption; Node 27 does not run on the floor); Python (applies only to an artefact shipped under an approved GEN-20 exception; interpreter and wheels at or below the floor).
- [ ] **Step 3:** Map rows, CHANGELOG bullet, audit rows.
- [ ] **Step 4: Verify** (Task 2 Step 4 commands plus `--check unique-ids enforcer-map links lint-cited review-rubric obligation-words should-conditions` on the five files) → exit 0.
- [ ] **Step 5: Commit** `Platform floor: GEN-21 and per-language rows`.

### Task 4: Rust file part 1 — tools, workspace, configs

**Files:**
- Create: `guidelines/rust-coding-guidelines.md` (header, §1 Tools, §2 Modularity, rule-to-enforcer map), `configs/rust/Cargo.workspace-lints.toml`, `configs/rust/clippy.toml`, `configs/rust/rustfmt.toml`, `configs/rust/deny.toml`, `configs/rust/rust-toolchain.toml`, `configs/rust/cargo-config.toml`
- Modify: `README.md` (index row `RS-`, baseline row), `configs/README.md`, `CHANGELOG.md`

**Interfaces:**
- Produces: rule IDs `RS-TOOL-n`, `RS-MOD-n`; the section order header later tasks follow (tools, modularity, predictability, safety, site agents, performance, style, testing, map).

- [ ] **Step 1: Verify live** (R17) and record: the Rust stable release to pin, edition 2024, resolver 3; cargo-deny, cargo-nextest, cargo-hack, cargo-mutants, cargo-fuzz, cargo-zigbuild versions; whether the pinned Cargo has a minimum-publish-age setting and a `build.warnings` setting.
- [ ] **Step 2: Scratch verification** with `RUSTUP_HOME`/`CARGO_HOME` in a scratch directory: a two-crate workspace with the baseline `[workspace.lints]`, `clippy.toml`, `rustfmt.toml`, `deny.toml`, `rust-toolchain.toml`; `cargo clippy --locked` and `cargo fmt --check` run clean; one member with its own full `[lints]` table instead of `lints.workspace = true` builds, and mixing both is rejected (Review Focus 3) — record the Cargo behaviour and version; `cargo deny check` runs. Build a trivial binary with the `cargo-config.toml` template for every target the scratch environment can reach (Review Focus 4); name the ones it cannot.
- [ ] **Step 3: Write** §1 Tools and §2 Modularity from design §8.1 and §8.2 (toolchain pin, lint table and groups, the chosen restriction lints with reasons, GEN-2 thresholds, warnings as errors, rustfmt, cargo-deny with the build-script allow list as a GEN-19 baseline, suppressions through a crate's own `[lints]` table plus a `lint-suppressions.yaml` entry with `#[allow]`/`#[expect]` banned, GEN-18 age check, workspace layout, binary crate wiring only, boundaries file and `cargo metadata` check, `pub(crate)`, additive features, `Cargo.lock` with `--locked`). Every [lint] row cites its config file; every [review] row cites a rubric question.
- [ ] **Step 4: Verify** (Task 3 Step 4 commands on the Rust and common files).
- [ ] **Step 5: Commit** `Rust guidelines: tools, workspace and baseline configs`.

### Task 5: Rust file part 2 — predictability, safety, builds, site agents

**Files:**
- Modify: `guidelines/rust-coding-guidelines.md` (§3 Predictability, §4 Safety, §5 Site agents, map), `configs/rust/clippy.toml` (`disallowed-*` entries), `configs/rust/Cargo.workspace-lints.toml` if lints are added, `guidelines/data-safety-coding-guidelines.md` (§4 Rust line), `guidelines/observability-coding-guidelines.md` (per-language line), `CHANGELOG.md`, audit file

**Interfaces:**
- Consumes: `RS-TOOL`/`RS-MOD` IDs and the section order from Task 4; GEN-20 (Task 2), GEN-21 (Task 3).
- Produces: `RS-PRE-n`, `RS-SAF-n`, `RS-AGT-n` (new section code `AGT` for site agents, declared in the file header as the Go file declares `PERF`).

- [ ] **Step 1: Verify live** and record: tokio and tokio-util versions; the size-and-count rotating log writer crate (confirm `tracing-appender` rotates by time only and pick one that enforces both); the Windows service crate; mimalloc; that `disallowed-methods` paths for `tokio::spawn`, `tokio::sync::mpsc::unbounded_channel`, `tokio::task::block_in_place`, `std::thread::sleep` are accepted by the pinned clippy (scratch run).
- [ ] **Step 2: Write** §3 from design §8.3 and §8.4 (errors and DATA-1 enum result; panic policy with `panic = "unwind"` and orderly stop; tokio-only task lifetime with `JoinSet`/`TaskTracker` and `CancellationToken`; bounds and deadlines; cancellation safety; blocking; explicit async close; global state; configuration with ranges; logging to rotating files with size and count, non-blocking bounded writer, log rotation as a policy deletion listed under DATA-10 once per workspace, `skip_all`, secrecy).
- [ ] **Step 3: Write** §4 from design §8.5 and §8.6 (`unsafe_code = "forbid"` and no `extern` in own crates; FFI exception per native library with the wrapper-crate rules and every new `unsafe` block listed by the gate; rustls; subprocess and file rules; `overflow-checks`; static musl with mimalloc; the per-binary glibc-2.28 dynamic-build exception; MSVC `+crt-static` and the Windows service route; GEN-21 for Rust). §5 site agents from design §8.9.
- [ ] **Step 4:** Data-safety §4 and observability per-language lines; map rows; CHANGELOG; audit.
- [ ] **Step 5: Verify** (Task 4 Step 4) → exit 0. **Step 6: Commit** `Rust guidelines: predictability, safety, builds and site agents`.

### Task 6: Rust file part 3 — performance, style, testing

**Files:**
- Modify: `guidelines/rust-coding-guidelines.md` (§6 Performance with section code `PERF`, §7 Style, §8 Testing, map), `configs/rust/*` if a setting is added, `guidelines/data-safety-coding-guidelines.md` §4 (DATA-9 Rust tool), `CHANGELOG.md`, audit file

**Interfaces:**
- Consumes: IDs and section order from Tasks 4-5.
- Produces: `RS-PERF-n`, `RS-STY-n`, `RS-TST-n`.

- [ ] **Step 1: Verify live** the benchmark tool and allocation counter to pin, `cargo-mutants` `--in-diff`, nextest filter and `--skip` forms, `#[ignore]` forms, proptest, loom/shuttle.
- [ ] **Step 2: Write** §6 from design §8.7 (hot crates tagged in the boundaries file; no per-item allocation with a benchmark and allocation budget; shared frames by reference-counted handles; bounded hops with a drop policy and counter; no per-item logging; no `dyn`, `format!` or `String` building per item), §7 style (rustfmt output, RFC 430 naming, the GEN-13 single-letter allowances for `T`, `E`, `f` in `fmt`), §8 from design §8.8 (nextest plus doctests; no sleeps; scoped subscriber; GEN-14 skip forms with the platform exception; GEN-15; GEN-17 with `cargo-mutants --in-diff` as DATA-9's Rust tool; proptest; cargo-fuzz for every parser; loom or shuttle; parity tests for rewrites; DATA-8 fakes including wrong identity).
- [ ] **Step 3:** Map rows; CHANGELOG; audit.
- [ ] **Step 4: Verify** (Task 4 Step 4) → exit 0. **Step 5: Commit** `Rust guidelines: performance, style and testing`.

### Task 7: Release v1.0.0

**Files:**
- Modify: every version line, `CHANGELOG.md`, `README.md`, `configs/README.md`

- [ ] **Step 1:** Replace "(unreleased)" with the release date in every version line and the CHANGELOG heading.
- [ ] **Step 2:** Re-check every pin added in this release against R17 for the release date (Review Focus 5); fix any that are too young.
- [ ] **Step 3:** CHANGELOG 1.0.0 complete: GEN-20 loosening (owner approval and reason), GEN-21 and the floor values, the Rust file by section with every RS rule ID range, `configs/rust/`, per-language floor rows, the self-check change, every number-changed rule.
- [ ] **Step 4: Verify the whole gate:** `cd tools && .venv/Scripts/python -m unittest discover -s tests && .venv/Scripts/python -m guidelines_check && .venv/Scripts/python -m guidelines_check report --base v0.4.0` → all exit 0.
- [ ] **Step 5:** `git grep -n -i -E "claude|co-authored-by|generated (by|with)" -- . ':!docs/design'` returns nothing; no project, product or customer names in shipped files.
- [ ] **Step 6: Commit** `Release v1.0.0`. Tagging and pushing follow the owner's instruction at hand-over.
