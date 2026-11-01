# Coding guidelines

> Organisation-wide coding guidelines and baseline lint configurations for every language we write. One objective drives them all: **predictable, modular code**. Read by every implementer and verifier session, human or agent; adopted by each project through a pinned version.

**Version:** 1.0.0 (2026-11-01). Changes: [CHANGELOG.md](CHANGELOG.md).

## Guidelines

Start with the common guidelines, then read only the file for the language you touch.

| File | Covers | Rule prefix |
|---|---|---|
| [common-coding-guidelines.md](guidelines/common-coding-guidelines.md) | Objective, principles P-1 to P-13, general rules, suppressions, review rubric, versioning | `P-`, `GEN-` |
| [go-coding-guidelines.md](guidelines/go-coding-guidelines.md) | Go: packages, modules and workspaces, errors, concurrency, logging and tracing, memory safety, performance, testing | `GO-` |
| [rust-coding-guidelines.md](guidelines/rust-coding-guidelines.md) | Rust: toolchain and lint baseline, Cargo workspaces and crates, errors, async tasks, safety, site agents, performance, testing | `RS-` |
| [cpp-coding-guidelines.md](guidelines/cpp-coding-guidelines.md) | C++20: ownership, RAII, error boundaries, hardening, sanitizers | `CPP-` |
| [typescript-coding-guidelines.md](guidelines/typescript-coding-guidelines.md) | TypeScript: strictness, modules, async, browser safety | `TS-` |
| [python-coding-guidelines.md](guidelines/python-coding-guidelines.md) | Python scripts and tools only where GEN-20 allows them: tooling inside a Python project, test harnesses, data, ML and research work, and a build, release, packaging, code-generation or CI job that depends on a library that exists only for Python | `PY-` |
| [shell-coding-guidelines.md](guidelines/shell-coding-guidelines.md) | Bash and POSIX shell scripts | `SH-` |
| [protobuf-coding-guidelines.md](guidelines/protobuf-coding-guidelines.md) | Protobuf, gRPC and Connect contracts | `PB-` |
| [secure-coding-guidelines.md](guidelines/secure-coding-guidelines.md) | Security rules for every language | `SEC-` |
| [observability-coding-guidelines.md](guidelines/observability-coding-guidelines.md) | Logs, metrics, traces, health and debug access for every language | `OBS-` |
| [data-safety-coding-guidelines.md](guidelines/data-safety-coding-guidelines.md) | Rules for code that deletes, overwrites, prunes or evicts data, for every language | `DATA-` |

Every language file has the same sections in the same order: tools, modularity, predictability, safety, style, testing, rule-to-enforcer map. Go adds a performance section after safety; Rust adds a site-agent section and a performance section after safety. Rule IDs are `<PREFIX>-<SECTION>-<N>` with section codes `TOOL`, `MOD` (modularity), `PRE` (predictability), `SAF` (safety), `STY` (style) and `TST` (testing); a language may add section codes (Go adds `PERF`; Rust adds `AGT` and `PERF`). Example: `GO-PRE-3`, the third predictability rule for Go.

## Baseline configurations

| Language | Files |
|---|---|
| All | [`.editorconfig`](.editorconfig), [`.gitattributes`](.gitattributes) |
| Go | [`configs/go/`](configs/go/) |
| Rust | [`configs/rust/`](configs/rust/) |
| C++ | [`configs/cpp/`](configs/cpp/) |
| TypeScript | [`configs/typescript/`](configs/typescript/) |
| Python | [`configs/python/`](configs/python/) |
| Shell | [`configs/shell/`](configs/shell/) |
| Protobuf | [`configs/protobuf/`](configs/protobuf/) |

## Adopting in a project

1. Pin a tag of this repository in the project's coding-guide document.
2. Copy or extend the baseline configurations; tighten, never loosen.
3. Write project-only rules in a project profile that cites the rule ID it extends.

Details: [common coding guidelines §5](guidelines/common-coding-guidelines.md#5-adopting-these-guidelines-in-a-project).

## Changing a guideline

Commit the change through the local pre-commit hook (see [Checking this repository](#checking-this-repository); this repository has no CI): the rule, its enforcer and the baseline configuration change together, with a CHANGELOG entry and the version bump of [§8](guidelines/common-coding-guidelines.md#8-versioning-of-this-repository). Each rule cites the primary source it rests on. A deleted, withdrawn or weakened rule needs a MAJOR version, a CHANGELOG entry that names it, and the repository owner's approval; in v0.4.0 the owner gives it by reviewing the gate-weakening report before the release.

## Checking this repository

A pre-commit hook checks every commit. Set it up once:

```sh
python -m venv tools/.venv
tools/.venv/Scripts/python -m pip install --require-hashes -r tools/requirements-dev.txt
git config core.hooksPath .githooks
```

On Linux and macOS, use `tools/.venv/bin/python` in place of `tools/.venv/Scripts/python`.

This repository's checker (`tools/guidelines_check`) and its hook (`.githooks/pre-commit`) stay in Python under GEN-20 (e): this sentence is the profile statement that lists the directory `tools/guidelines_check` and the file `.githooks/pre-commit` under the release tag v0.4.0, and the limit is reached when the lines replaced since that tag exceed half of a file as it stood at the tag, after which the replacement follows GEN-20 (a) to (d).

The hook is a Python script (`.githooks/pre-commit`, with the shebang `#!/usr/bin/env python3`) and needs no Bash, so it runs the same on Windows, Linux and macOS. Git starts it, and it needs `python3` on the path with Python 3.12 or later:

- Windows: Git for Windows starts hooks through its bundled shell, which honours the shebang and finds `python3` on the path. The Python install manager and the Microsoft Store Python provide `python3`; an older python.org installer provides only `python` and `py`, so add a `python3` alias or copy of `python.exe` to a directory on the path.
- Linux and macOS: `python3` is the standard name; `python` often does not exist.

The hook does not need `tools/.venv` to be active, but the `python3` that starts it must be 3.12 or later even when the venv exists: the hook imports the gate (standard library only) into that interpreter, and it exits with 2 and a message if `python3` is older. The gate (the same as `python -m guidelines_check gate`) finds the pinned tools in `tools/.venv` (`Scripts` on Windows, `bin` elsewhere) and starts each one by its full path. If `tools/.venv` is missing, the hook prints the setup lines above and exits with 2.

The checks read the files in the working tree, not the commit. So before any step, the gate fails (exit 1) when a file under `guidelines/`, `configs/`, `tools/`, `.githooks/`, or `README.md`, `CHANGELOG.md` or `lint-suppressions.yaml` has unstaged changes or is untracked and not ignored; git compares the working tree with the index the commit is made from. Stage the files, or set them aside with `git stash push --keep-index --include-untracked`, and commit again. To check the working tree as it is, without a commit, run `python -m guidelines_check gate --allow-dirty` from `tools/`; the hook itself never skips this check.

The gate then runs these in order and stops at the first failure (exit 1; exit 0 when all pass):

```sh
ruff check --ignore-noqa tools .githooks/pre-commit
ruff format --check tools .githooks/pre-commit
cd tools
mypy --config-file ../configs/python/mypy.ini guidelines_check tests ../.githooks/pre-commit
python -m unittest discover -s tests
python -m guidelines_check
python -m guidelines_check report
```

To run the gate without a commit, run `.githooks/pre-commit` or `python -m guidelines_check gate` from `tools/`.

The hook script is checked like the rest of `tools/` (it takes its ruff settings from `.githooks/ruff.toml`). The first three use the pinned tools in `tools/.venv`. The last three run the unit tests, the rule checks and the gate-weakening report. The rule checks include `suppression-expiry`, which fails on an entry of `lint-suppressions.yaml` whose `expires:` date is before today (UTC), and on a line of that file it cannot parse.

Each step's output is shown when the step ends, not while it runs, and a failing step's own output comes before the `pre-commit: ERROR` line.

The gate-weakening report blocks a commit (exit 1) when a rule is deleted, withdrawn or weakened without a MAJOR version and a mention in the newest CHANGELOG section, or a number in a rule changes without that mention. With both, it lists the change for the owner and does not block: in v0.4.0 the owner's approval is read from the report, not checked by the gate. The hook prints the report, and the owner reads it there.

Known limits: the gate-weakening report compares rule rows: deleted and withdrawn rules, enforcer marks, "must" counts and the numbers in the rule text. It does not yet report other changes to rule text, rubric rows, baseline configuration lines or the prose of common §6 and §8. Reporting those is planned for v0.5.0, with signed releases.
