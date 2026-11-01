# Coding guidelines

> Organisation-wide coding guidelines and baseline lint configurations for every language we write. One objective drives them all: **predictable, modular code**. Read by every implementer and verifier session, human or agent; adopted by each project through a pinned version.

**Version:** 0.3.0 (2026-10-09). Changes: [CHANGELOG.md](CHANGELOG.md).

## Guidelines

Start with the common guidelines, then read only the file for the language you touch.

| File | Covers | Rule prefix |
|---|---|---|
| [common-coding-guidelines.md](guidelines/common-coding-guidelines.md) | Objective, principles P-1 to P-13, general rules, suppressions, review rubric, versioning | `P-`, `GEN-` |
| [go-coding-guidelines.md](guidelines/go-coding-guidelines.md) | Go: packages, modules and workspaces, errors, concurrency, logging and tracing, memory safety, performance, testing | `GO-` |
| [cpp-coding-guidelines.md](guidelines/cpp-coding-guidelines.md) | C++20: ownership, RAII, error boundaries, hardening, sanitizers | `CPP-` |
| [typescript-coding-guidelines.md](guidelines/typescript-coding-guidelines.md) | TypeScript: strictness, modules, async, browser safety | `TS-` |
| [python-coding-guidelines.md](guidelines/python-coding-guidelines.md) | Python for tooling, CI and tests | `PY-` |
| [shell-coding-guidelines.md](guidelines/shell-coding-guidelines.md) | Bash and POSIX shell scripts | `SH-` |
| [protobuf-coding-guidelines.md](guidelines/protobuf-coding-guidelines.md) | Protobuf, gRPC and Connect contracts | `PB-` |
| [secure-coding-guidelines.md](guidelines/secure-coding-guidelines.md) | Security rules for every language | `SEC-` |
| [observability-coding-guidelines.md](guidelines/observability-coding-guidelines.md) | Logs, metrics, traces, health and debug access for every language | `OBS-` |
| [data-safety-coding-guidelines.md](guidelines/data-safety-coding-guidelines.md) | Rules for code that deletes, overwrites, prunes or evicts data, for every language | `DATA-` |

Every language file has the same sections in the same order: tools, modularity, predictability, safety, style, testing, rule-to-enforcer map. Go adds a performance section after safety. Rule IDs are `<PREFIX>-<SECTION>-<N>` with section codes `TOOL`, `MOD` (modularity), `PRE` (predictability), `SAF` (safety), `STY` (style) and `TST` (testing); a language may add one (Go adds `PERF`). Example: `GO-PRE-3`, the third predictability rule for Go.

## Baseline configurations

| Language | Files |
|---|---|
| All | [`.editorconfig`](.editorconfig), [`.gitattributes`](.gitattributes) |
| Go | [`configs/go/`](configs/go/) |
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

Open a pull request that changes the rule, its enforcer and the baseline configuration together, with a CHANGELOG entry and the version bump of [§8](guidelines/common-coding-guidelines.md#8-versioning-of-this-repository). Each rule cites the primary source it rests on. A deleted, withdrawn or weakened rule needs a MAJOR version, a CHANGELOG entry that names it, and the repository owner's approval; in v0.4.0 the owner gives it by reviewing the gate-weakening report before the release.

## Checking this repository

A pre-commit hook checks every commit. Set it up once:

```sh
python -m venv tools/.venv
tools/.venv/Scripts/python -m pip install --require-hashes -r tools/requirements-dev.txt
git config core.hooksPath .githooks
```

On Linux and macOS, use `tools/.venv/bin/python` in place of `tools/.venv/Scripts/python`.

The hook is a Bash script and needs Bash 4.4 or later. The Bash that ships with macOS is older, so install a newer one and put it first on the path.

The hook runs these in order and stops at the first failure:

```sh
ruff check --ignore-noqa tools
ruff format --check tools
cd tools
mypy --config-file ../configs/python/mypy.ini guidelines_check tests
python -m unittest discover -s tests
python -m guidelines_check
python -m guidelines_check report
```

The first three use the pinned tools in `tools/.venv`. The last three run the unit tests, the rule checks and the gate-weakening report.

In v0.4.0 the gate-weakening report does not block a commit. The hook prints it, and the owner reads it there.
