# Coding guidelines

> Organisation-wide coding guidelines and baseline lint configurations for every language we write. One objective drives them all: **predictable, modular code**. Read by every author and reviewer; adopted by each project through a pinned version.

**Version:** 0.2.0 (draft, 2026-10-09). Changes: [CHANGELOG.md](CHANGELOG.md).

## Guidelines

Start with the common guidelines, then read only the file for the language you touch.

| File | Covers | Rule prefix |
|---|---|---|
| [common-coding-guidelines.md](guidelines/common-coding-guidelines.md) | Objective, principles P-1 to P-11, general rules, suppressions, review rubric, versioning | `P-`, `GEN-` |
| [go-coding-guidelines.md](guidelines/go-coding-guidelines.md) | Go: packages, modules and workspaces, errors, concurrency, logging and tracing, memory safety, performance, testing | `GO-` |
| [cpp-coding-guidelines.md](guidelines/cpp-coding-guidelines.md) | C++20: ownership, RAII, error boundaries, hardening, sanitizers | `CPP-` |
| [typescript-coding-guidelines.md](guidelines/typescript-coding-guidelines.md) | TypeScript: strictness, modules, async, browser safety | `TS-` |
| [python-coding-guidelines.md](guidelines/python-coding-guidelines.md) | Python for tooling, CI and tests | `PY-` |
| [shell-coding-guidelines.md](guidelines/shell-coding-guidelines.md) | Bash and POSIX shell scripts | `SH-` |
| [protobuf-coding-guidelines.md](guidelines/protobuf-coding-guidelines.md) | Protobuf, gRPC and Connect contracts | `PB-` |
| [secure-coding-guidelines.md](guidelines/secure-coding-guidelines.md) | Security rules for every language | `SEC-` |
| [observability-coding-guidelines.md](guidelines/observability-coding-guidelines.md) | Logs, metrics, traces, health and debug access for every language | `OBS-` |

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

Open a pull request that changes the rule, its enforcer and the baseline configuration together, with a CHANGELOG entry and the version bump of [§8](guidelines/common-coding-guidelines.md#8-versioning-of-this-repository). Each rule cites the primary source it rests on.
