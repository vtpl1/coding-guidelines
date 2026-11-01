# Design: Rust guidelines and the platform floor (v1.0.0)

Design document, 2026-11-01. Items marked **[call]** are the designer's defaults, not the owner's decisions; they are open to change.

## 1. Intent and why

The organisation will write its site agents and services in Rust. The first is a database syncer that runs as a service on customer sites (Linux and Windows); later, an edge recorder (RTSP/RTP ingest, clip writing, gRPC) and an RTSP server will be rewritten from C++ into Rust. All code is written, verified and merged by AI agent sessions; the owner reviews the final product (v0.4.0 §1).

Today a Rust author gets only the common, data-safety, secure and observability rules: no toolchain pin, no lint baseline, no rules for the bugs that matter most in long-running async services (tasks nobody stops, unbounded channels, `unwrap` on a failure path, a panic that leaves half a process running). This release adds a Rust guideline file and baseline configurations, written under v0.4.0's rules from the start.

Release binaries ship to customer sites with old operating systems. The release also adds one cross-language rule that fixes the oldest platform every release binary must run on, so a build on a new machine cannot silently drop old sites.

## 2. Goals

1. `guidelines/rust-coding-guidelines.md` (prefix `RS-`) in the repository's section order (tools, modularity, predictability, safety, performance, style, testing, rule-to-enforcer map), with every rule decidable by a verifier session or enforced by a tool.
2. `configs/rust/` baselines: workspace lint table, `clippy.toml`, `rustfmt.toml`, `deny.toml`, a `rust-toolchain.toml` template, and a `.cargo/config.toml` template for static release builds.
3. A common rule for the platform floor, with a row in each language file that builds release binaries (Go, C++, Rust, TypeScript/Node, Python).
4. The Rust file implements the v0.4.0 rules for Rust: P-13 and DATA-1/DATA-9 rows, GEN-14, GEN-15, GEN-17, GEN-18, the rubric citations.
5. GEN-20 is widened so that a Rust product's own host tools and build code may be Rust (§7.3). This is the release's one loosening, approved by the owner, so the release is **v1.0.0** (common §8).

## 3. Non-goals

- Rules for Rust libraries published for other projects (semver, minimum supported Rust version, public API stability). Every Rust crate is part of an executable's workspace (owner, 2026-11-01). A library section can be added in a later MINOR release.
- Signed releases and the wider gate-weakening report: a later release, when the owner has a hardware security key (owner, 2026-11-01).
- Rewriting any existing service. The guidelines must make the rewrites possible, not perform them.

## 4. Anti-goals

- A rule that makes a site agent impossible to build (for example banning every dependency that uses `unsafe` internally).
- A platform floor that a project can weaken silently by requiring a newer platform.
- A performance rule applied to code that is not on a throughput-critical path.
- Restating a common, data-safety, secure or observability rule instead of naming the Rust form that implements it.

## 5. Constraints

- All v0.4.0 conventions: rule tables with ID, principle and enforcer; RFC 2119 words; every "should" with unless/except; [review] rules cite rubric questions (R-n, R-Dn, R-Tn); no AI attribution; no project, product or customer names in shipped files.
- Tool pins follow ruling R17 of v0.4.0: the newest stable release published at least 30 days before the release date, newer only for a named security advisory; each pin is verified live and cited with a link and date.
- GEN-20 is widened (§7.3), which common §8 treats as a loosening: the release is MAJOR, **v1.0.0**, its CHANGELOG names GEN-20, and the owner has approved it (2026-11-01). Everything else only adds or tightens. The self-check must pass with every check enabled; the gate-weakening report against v0.4.0 must show only the GEN-20 change as weakened, and the release check must pass with the MAJOR version and the CHANGELOG mention.
- The self-check (`tools/guidelines_check`) must learn the `RS` rule prefix.

## 6. Decided by the owner (2026-11-01)

| Topic | Decision |
|---|---|
| Release | Rust guidelines and the platform floor together; signed releases later. Because GEN-20 is widened, the release is v1.0.0 |
| Host tools of a Rust product | A Rust product's installer, updater, maintenance and diagnostics tools, and its build code (`build.rs`, `xtask`), may be Rust, in the product's workspace, after research comparing Rust and Go for these tools (code shared with the service instead of duplicated, mature self-update and signature crates, one toolchain per product) |
| Scope | Final executables only; internal library crates inside one workspace; no published crates |
| `unsafe` and FFI | Forbidden in the organisation's own crates. Every exception needs the owner's approval (a project-profile entry, listed by the gate, GEN-19) |
| Panics | A panic in any task stops the whole agent in an orderly way; the service manager restarts it |
| Logs | Rotating files in the agent's own log directory, with stated size and count limits |
| Linux release builds | Fully static musl |
| Toolchain | `rust-toolchain.toml` is the single source of the version; the dev container is built from it; Windows uses rustup with the same file |
| Exception routes | Planned now for the rewrites: an owner-approved FFI exception for a native library (for example a media codec library), and an owner-approved glibc-2.28 dynamic build instead of musl for a binary that must link a C library (for example an ODBC driver manager) |
| Platform floor | Linux x86-64 and arm64: glibc ≥ 2.28, kernel ≥ 4.18 (the RHEL 8 family; also covers Ubuntu 20.04 and Debian 11). Windows 11 (a build Microsoft still services), Windows 10 Enterprise LTSC 2019 and IoT Enterprise LTSC 2021, Windows Server 2019 (build 17763) or later; ordinary Windows 10 is out. CPU x86-64-v1 and ARMv8.0-A; newer instructions only behind run-time detection |

## 7. Part 1: the platform floor (common rule)

### 7.1 Rule (draft; the builder writes the final wording and the next free GEN number)

**GEN-21 Release binaries run on the platform floor.** Every binary a release ships must run on the floor of §6, built so that no newer system library, kernel feature or CPU instruction is required. A project profile may extend the floor to older platforms (ruling R5 of the implementation: the floor is the oldest platform that must keep working); a profile value, release binary or toolchain that requires a newer platform than the floor, which drops sites, or a binary that cannot meet the floor, is a gate-weakening change under GEN-19 (owner approval, listed by the project's gate). A tool upgrade whose release notes drop support for any floor platform must not be adopted. The floor values are stated once, in common §4, with the date they were last reviewed; the next review is due before any toolchain in use raises its own minimum above them (the first known case: Node 27 needs glibc 2.34) **[call: review date as part of the rule]**.

Enforcer: [ci] each release binary is started (version or self-test command) in the floor test images — a RHEL 8-family container and `debian:bullseye` for Linux (these test the C library and loader, not the kernel), Windows Server 2019 (`servercore:ltsc2019` with Hyper-V isolation, or a VM) for Windows; the kernel floor is decided by checking each toolchain's documented minimum kernel at every toolchain change **[call: no VM kernel test]**; [review] with a rubric sub-question for a new release binary or a changed build configuration.

### 7.2 Per-language rows

Each language file that builds release binaries gets one row saying how it meets the floor; the builder verifies each claim against current toolchain documentation:

- **Go:** `CGO_ENABLED=0` static binaries (already GO-SAF-2/GO-MOD-24); `GOAMD64=v1`, `GOARM64=v8.0` set explicitly; the Go release's own minimum (kernel 3.2, Windows 10 / Server 2016) is checked on every toolchain bump.
- **C++:** built against a glibc-2.28 sysroot or in a RHEL 8-family build image, `-march=x86-64` / `-march=armv8-a` set explicitly, libstdc++ linked statically or shipped; MSVC targets Windows 10 / Server 2016 or later with the static or OS-provided UCRT.
- **Rust:** §8.6.
- **TypeScript on Node:** the Node line's minimum glibc and Windows versions are checked against the floor before adoption (Node 24 and 26 need glibc 2.28; Node 27 does not run on the floor).
- **Python:** GEN-20 keeps Python off customer sites, so the row applies only to a Python artefact shipped under an approved exception: such an artefact bundles an interpreter whose minimum glibc is at or below the floor, and its wheels are `manylinux_2_28` or older tags **[call]**.

### 7.3 GEN-20 widened for Rust products (owner decision)

GEN-20 (a) and (b) are amended: a product written in Rust may write its own host tools (installers, updaters, maintenance, setup, health and diagnostics tools) and its own build code (`build.rs`, `xtask`, the workspace boundaries script) in Rust. Conditions, all decidable:

- the tools live in the product's Cargo workspace as additional binaries and reuse its crates for configuration, paths, version and manifest types, service names, signature verification and the status client — duplicating any of them in a tool is a finding;
- they are synchronous (no async runtime; a blocking HTTP client if HTTP is needed), keep the last good version, and roll back on a failed update;
- they meet every Rust rule of this release, including the platform floor and the no-`unsafe` rule (service control through a maintained service crate; a direct Win32 call goes through the FFI exception route);
- a tool shared by products in several languages (for example a fleet-wide updater) stays Go.

The CHANGELOG names GEN-20 as loosened, with the owner's approval and the reason.

## 8. Part 2: Rust guidelines

### 8.1 Workspace and modularity (content to keep; final wording and numbering by the builder)

- One Cargo workspace per repository; crates under `crates/`; `[workspace.package]`, `[workspace.dependencies]` and `[workspace.lints]` inherited by every member (`.workspace = true`); `resolver = "3"`; edition 2024.
- A binary crate holds wiring only (configuration, object graph, runtime, signal and service handling, exit); everything else lives in library crates named for what they provide (GEN-1). A crate is the seam a tool can check; allowed edges between workspace crates are listed in a boundaries file and checked by a `cargo metadata` script **[call]**.
- Visibility `pub(crate)` unless the item is used by another workspace crate; `unreachable_pub` on.
- Cargo features only add behaviour; CI builds the feature combinations the workspace declares (`cargo hack`, if a workspace has optional features).
- `Cargo.lock` committed; every build and test uses `--locked`.

### 8.2 Tools

- `rust-toolchain.toml` pins an exact stable release (channel `"1.x.y"`, `profile = "minimal"`, components rustfmt and clippy, the release targets) at the newest stable release allowed by R17; the dev container image is built from it and pinned by digest.
- Lint levels in `[workspace.lints]` only; clippy groups `correctness`, `suspicious`, `complexity`, `perf`, `style`, `pedantic`, `cargo` at deny (priority -1), plus named `restriction` lints, never the whole restriction group (the builder chooses the list, verified against the pinned clippy; starting points: `unwrap_used`, `expect_used`, `panic`, `todo`, `unimplemented`, `dbg_macro`, `print_stdout`, `print_stderr`, `indexing_slicing`, `allow_attributes`, `allow_attributes_without_reason`, `wildcard_enum_match_arm`, `as_conversions`, `undocumented_unsafe_blocks`, `multiple_unsafe_ops_per_block`), and rustc lints `unsafe_code = "forbid"`, `unreachable_pub`, `missing_debug_implementations`, `unused_crate_dependencies`.
- `clippy.toml` thresholds matching GEN-2 (`too-many-arguments-threshold`, `too-many-lines-threshold`, `excessive-nesting-threshold`); `disallowed-methods`, `disallowed-types` and `disallowed-macros` for the bans of §8.3 and §8.4.
- Warnings are errors in CI (`CARGO_BUILD_WARNINGS=deny` or the equivalent the pinned Cargo supports).
- `rustfmt.toml` with stable options only.
- `cargo-deny`: advisories (vulnerabilities and unmaintained crates fail), licences on an allow list, `sources` limited to crates.io, `bans` with an allow list of crates permitted to run build scripts or be proc macros — adding to that list, or to any `deny.toml` exception, is a baseline change under GEN-19.
- Suppressions (GEN-7 kept as is) **[call]**: inline `#[allow]` and `#[expect]` are both banned (`allow_attributes`, plus a [ci] scan for `#[expect`). A lint is turned off only for a whole crate, in that crate's own `[lints]` table in its `Cargo.toml` (a crate that does not inherit the workspace table, holding the full workspace list with the one change), with a matching `lint-suppressions.yaml` entry whose `path` is the crate; code that needs the exception is moved into a small crate of its own. The builder verifies that Cargo allows a member to define its own table instead of `lints.workspace = true`, and that a CI check compares that table with the workspace table so only the recorded lint differs.
- GEN-18 for Rust: the age floor is enforced by a [ci] check of each added or changed crate version's crates.io publish time (and by Cargo's minimum-publish-age setting if the pinned Cargo has one; the builder verifies).

### 8.3 Predictability

- **Errors:** library crates expose typed errors (`thiserror`); the binary may use `anyhow` with context. No `unwrap`, `expect`, `panic!`, `todo!`, `unimplemented!` outside tests (clippy restriction lints); `#[must_use]` results are never discarded; `let _ =` on a `Result` needs a reason. DATA-1 for Rust: a read that can lead to a destructive operation returns a type that tells complete, empty, partial and failed apart (an enum, not `Option` or a default).
- **Panics (owner decision):** a panic in any task is a bug that stops the whole agent in an orderly way: stop accepting work, cancel all tasks, flush logs, exit non-zero within a stated deadline; the service manager restarts it. `panic = "unwind"` in the release profile so the panic is caught and reported with its reason before the stop; a `JoinError` that `is_panic()` triggers the stop.
- **Async and task lifetime (tokio only [call]):** every task is started in a `JoinSet` or `tokio_util::task::TaskTracker` owned by a scope that joins it; bare `tokio::spawn` is banned outside the wiring module (`disallowed-methods`); stop through `tokio_util::sync::CancellationToken`; shutdown is signal → cancel → close and wait on the tracker under a deadline.
- **Bounds:** channels are bounded (`mpsc::channel(n)`) with a stated policy when full; `unbounded_channel` banned; fan-out bounded by a semaphore; every outbound call and wait has a deadline (`tokio::time::timeout` or a client timeout); retries bounded.
- **Cancellation safety:** every branch of a `select!` in a loop is cancel-safe or pinned outside the loop; each public async function's documentation states whether it is cancel-safe.
- **Blocking:** blocking or CPU work goes to `spawn_blocking` or a dedicated thread; `block_in_place` and `std::thread::sleep` banned in async crates; no `std::sync::Mutex` guard held across `.await` (`await_holding_lock`).
- **No async drop:** a type that owns an async resource exposes an explicit `async fn close`/`shutdown`; `Drop` only does synchronous cleanup or logs a leak.
- **Global state:** no `static mut`; `LazyLock`/`OnceLock` only for immutable data; only the binary sets global subscribers, providers and the allocator; environment variables read only in `main` (`env::set_var` is `unsafe` in edition 2024 and therefore already banned).
- **Configuration:** parsed once at start into typed structs (`serde` with `deny_unknown_fields`), validated with ranges (DATA-3 parameters included), passed down.

### 8.4 Logging and telemetry (owner decision: rotating files)

- Libraries use only `tracing` macros; only the binary builds the subscriber.
- Logs go to rotating files in the agent's own log directory, with a stated maximum file size and file count; deleting the oldest file on rotation is a policy deletion (data-safety §2): the size and count are its stated rule (DATA-3), deletions are counted (DATA-7), and the log writer is listed as a destructive unit (DATA-10) once per workspace **[call: no carve-out]**; the writer is non-blocking with a bounded queue and counts dropped lines (OBS-18); the builder names a writer crate that enforces both size and count (the common `tracing-appender` rotates by time only — verify and choose) **[call: size and count both mandatory]**.
- One INFO record at start states the log path and limits (OBS-15); log files are readable only by the agent's own user; secrets are `secrecy` types and never reach a log (SEC-8).
- `#[instrument]` always uses `skip_all` with explicit `fields(...)`; structured fields with a static message; trace context propagated by the transport layer when the agent speaks HTTP or gRPC (OBS-11).

### 8.5 Safety

- `unsafe_code = "forbid"` and no `extern` blocks in the organisation's own crates (owner decision). Dependencies may use `unsafe` internally; they are controlled by `cargo-deny` and the build-script allow list **[call: the rule governs the organisation's code; dependencies are governed by cargo-deny]**.
- **FFI exception route (owner decision):** a project that must call a native library (for example a media codec library) records an owner-approved profile entry (GEN-19) for **each native library** **[call]**; every new `unsafe` block, even inside an approved wrapper crate, appears in the project's gate output. Then: all FFI and `unsafe` lives in one wrapper crate per native library that exposes a safe API; that crate alone sets `unsafe_code = "deny"` with `#[expect(unsafe_code, reason)]` per block, `undocumented_unsafe_blocks` and `multiple_unsafe_ops_per_block` on, a `// SAFETY:` comment on each block, a `# Safety` section on each `unsafe fn`; panics never cross the boundary (`catch_unwind` at every callback); tests run under Miri where Miri supports them and under `cargo careful` otherwise; every parser of data coming back from the library has a fuzz target. Running the native tool as a separate process is preferred where latency allows **[call]**.
- TLS through `rustls`; cryptography only from vetted crates; secrets in `secrecy` types.
- Subprocesses: `tokio::process::Command` with an argument vector, `kill_on_drop(true)`, a deadline, captured output capped in size, no shell (SEC-6).
- Files: atomic replacement (write, flush, `sync_all`, rename, sync the directory on Linux) at the durability points the design states (DATA-6); paths confined to a configured root.
- Release profile: `overflow-checks = true`.

### 8.6 Builds and the platform floor

- Linux release binaries are fully static musl builds (`x86_64-unknown-linux-musl`, `aarch64-unknown-linux-musl`) with mimalloc as the global allocator set in the binary crate **[call: mimalloc]**; `-C target-cpu` is not raised above the floor.
- **Dynamic-build exception route (owner decision):** a binary that must link a C library that cannot be linked statically (for example an ODBC driver manager) records an owner-approved profile entry **for that binary** (separate from any FFI approval) **[call]** and is built for `*-unknown-linux-gnu` against glibc 2.28 (with `cargo-zigbuild` targeting `…-gnu.2.28`, or in a RHEL 8-family build image — the builder verifies and names one), and is started in the floor test images like every other binary.
- Windows: `x86_64-pc-windows-msvc` with `+crt-static`; the binary runs as a Windows service through a service crate the builder names; stop requests and Linux signals go through one shutdown path.

### 8.7 Performance (hot crates) [call: included now because the planned rewrites need it]

Mirrors Go §5. A project tags the crates that run per item on a throughput-critical path (per frame, packet or sample) as hot in its boundaries file; these rules apply only there:

- No allocation per item in steady state; buffers reused (`bytes::BytesMut`/`Bytes`, a pool or ring sized at start); each hot public function has a benchmark with an allocation budget asserted (benchmark tool and allocation counter chosen and pinned by the builder).
- Frames shared between consumers by reference-counted handles, never copied per consumer.
- Every hop has a bounded queue with a stated drop policy and a counter; a slow consumer never slows the producer of a critical path.
- No logging per item; counters only, state changes logged once (OBS-18).
- No `dyn` dispatch, `format!`, or `String` building per item; generics or concrete types between hot crates.

### 8.8 Testing

- `cargo nextest` for tests, `cargo test --doc` for doctests; tests never sleep (`#[tokio::test(start_paused = true)]` or an injected clock); a scoped tracing subscriber in tests, never the global one.
- GEN-14: no `#[ignore]` and no test filtering in CI (nextest filter sets, `--skip`, `--exact`), except a platform condition (`#[cfg_attr(not(target_os = "…"), ignore = "<tracked ID>")]`).
- GEN-15: every test asserts something; GEN-17: `cargo-mutants` on the critical-path crates, restricted to changed lines (`--in-diff`), surviving mutants killed or recorded as equivalent.
- `proptest` for state machines and planners; `cargo-fuzz` for every parser and decoder of external input (network protocols, file formats, configuration), with a corpus in the repository.
- Concurrency: `loom` for lock-free code, or `shuttle` for larger concurrent state machines, where the crate has such code.
- **Parity tests for rewrites [call]:** a Rust rewrite of a service bound to a legacy service's exact output proves it with golden or oracle tests: recorded legacy inputs replayed, outputs compared byte for byte (files, database rows, wire messages), each difference either fixed or recorded as a deliberate, documented change.
- DATA-8 for Rust: fakes for every store an adapter talks to (a trait in the core crate, an in-memory implementation behind a `testkit` feature) that can fail, time out, return empty or partial, and wrong identity (DATA-2).

### 8.9 Site-agent section [call: inside the Rust file, after Safety]

Rules every long-running agent meets: service lifecycle (signal or service stop → not ready → drain → exit with a defined code), liveness and readiness (OBS-14), the panic policy of §8.3, a local status endpoint bound to loopback (OBS-16), bounded on-disk buffers with a stated full policy (P-2), and health and diagnostics redacted before upload (SEC-8).

## 9. Deliverables

- `guidelines/rust-coding-guidelines.md`: new, with the rule-to-enforcer map; README index row (prefix `RS-`).
- `configs/rust/`: `Cargo.workspace-lints.toml` (the `[workspace.lints]` table to copy), `clippy.toml`, `rustfmt.toml`, `deny.toml`, `rust-toolchain.toml` (template), `cargo-config.toml` (template for `.cargo/config.toml`: musl targets, `+crt-static`); `configs/README.md` rows.
- Common §4: GEN-21 (platform floor) with its rubric sub-question; GEN-20 amended (§7.3) and R-9i updated; per-language rows in Go, C++, TypeScript and Python files (§7.2).
- Data-safety §4 and observability per-language lines: the Rust rows.
- `tools/guidelines_check`: `RS` added to the rule prefixes, with a test.
- `CHANGELOG.md` 1.0.0 entry naming GEN-20 as loosened (owner approval, reason); every version line 1.0.0; the audit table extended for any changed enforcer.

## 10. Left to the builder

- Final wording and numbering of every RS rule and GEN-21; which rubric question each [review] rule cites (adding sub-questions only where none covers it).
- The exact clippy restriction-lint list, thresholds and `disallowed-*` entries, verified against the pinned clippy.
- Every pinned version (Rust, cargo-deny, cargo-nextest, cargo-mutants, cargo-fuzz, cargo-hack, cargo-zigbuild, mimalloc, tokio and tokio-util as named examples) under R17, each verified live.
- The size-and-count log writer, the Windows service crate, the benchmark and allocation-counting tools.
- Whether `cargo-semver-checks`, `cargo-vet` or `cargo-udeps` add value for executables-only workspaces (default: not required).
