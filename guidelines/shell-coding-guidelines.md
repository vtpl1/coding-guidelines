# Shell coding guidelines

> Rules for Bash and POSIX shell scripts. Read by every implementer and verifier session, human or agent, working on a `.sh` file, after the [common coding guidelines](common-coding-guidelines.md).

**Version:** 0.3.0 (2026-10-09). Base: [Google Shell Style Guide](https://google.github.io/styleguide/shellguide.html).

## 1. Tools

| Id | Rule | Enforcer |
|---|---|---|
| SH-TOOL-1 | Every shell script must pass ShellCheck v0.11.0 ([releases](https://github.com/koalaman/shellcheck/releases)) with the baseline [`configs/shell/.shellcheckrc`](../configs/shell/.shellcheckrc) | [lint] ShellCheck |
| SH-TOOL-2 | Scripts should be formatted with shfmt (`-i 2 -ci -bn`); the version is pinned per project (unverified release year of v3.14.1) | [lint] shfmt `-d` |

## 2. Modularity

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| SH-MOD-1 | Shell is for glue only: starting programs, moving files, setting up a host. A script longer than 100 lines, with non-trivial control flow or data structures, or that must run on Windows must be written in Python or Go instead | P-6 | [review]; [ci] line-count check |
| SH-MOD-2 | Code must be in functions with `local` variables; the last line is `main "$@"` | P-8 | [review] |
| SH-MOD-3 | A script must not `source` another script except a shared library in the same repository, named `*.lib.sh`, that only defines functions | P-7, P-8 | [review] |

## 3. Predictability

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| SH-PRE-1 | An executable script must start `#!/usr/bin/env bash` and `set -euo pipefail`. A `#!/bin/sh` script is allowed only where Bash is absent (for example a minimal container) and then uses `set -eu` | P-4 | [lint] ShellCheck; [review] |
| SH-PRE-2 | `set -e` is a guard, not error handling. It is ignored in `if`/`while` conditions, after `!`, in all but the last command of `&&`/`||` lists, and in `$(…)` unless `shopt -s inherit_errexit` is set ([POSIX `set`](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/V3_chap02.html)). A failure that matters must be checked explicitly | P-4 | [review] |
| SH-PRE-3 | Bash scripts should set `shopt -s inherit_errexit` after `set -euo pipefail` | P-4 | [review] |
| SH-PRE-4 | A temporary file or directory must come from `mktemp` and be removed by a `trap … EXIT` | P-1 | [review] |
| SH-PRE-5 | A background job (`&`) must be waited for or killed on every path, including `trap` on `EXIT`, `INT` and `TERM` | P-3 | [review] |
| SH-PRE-6 | A wait for an external condition must have a timeout (`timeout`, a bounded retry loop) | P-2 | [review] |
| SH-PRE-7 | Diagnostics go through one `log` function that writes `<script>: <LEVEL>: <message>` to stderr with the levels of OBS-5; stdout carries only data output. The exit code is non-zero on any failure and documented when more than 0 and 1 are used | P-4 | [review] |

## 4. Safety

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| SH-SAF-1 | Every expansion must be quoted: `"${var}"`, `"$@"`, `"$(cmd)"` | P-9 | [lint] ShellCheck SC2086, SC2068 |
| SH-SAF-2 | Argument lists must be arrays, never strings split by the shell | P-9 | [lint] ShellCheck SC2206, SC2207 |
| SH-SAF-3 | `eval` must not be used | P-9 | [review] |
| SH-SAF-4 | A secret must not appear on a command line (visible in the process list) or under `set -x`; pass it through a file descriptor or a file with mode 0600 | P-1 | [review] |
| SH-SAF-5 | Input used in a path must be validated before use; `rm -rf "${dir}"` must guard against an empty `dir` (`"${dir:?}"`) | P-9 | [lint] ShellCheck SC2115 |

## 5. Style

| Id | Rule | Enforcer |
|---|---|---|
| SH-STY-1 | Two-space indent; `[[ … ]]` in Bash; `$(…)` not backticks; `lower_snake_case` functions and locals; `UPPER_SNAKE_CASE` constants and exported variables declared `readonly` | [lint] ShellCheck, shfmt; [review] |
| SH-STY-2 | A file comment states the purpose and the usage; each non-trivial function has a comment that states arguments, outputs and exit codes | [review] |
| SH-STY-3 | ShellCheck exceptions go in `lint-suppressions.yaml`, never as `# shellcheck disable=` lines (GEN-7) | [ci] |

## 6. Testing

| Id | Rule | Enforcer |
|---|---|---|
| SH-TST-1 | A script that changes a host must have a dry-run mode or a test that runs it in a disposable container | [review] |
| SH-TST-2 | CI runs ShellCheck on every `*.sh` file and every file whose shebang names a shell | [ci] |

## 7. Rule-to-enforcer map

| Rules | Check | Kind |
|---|---|---|
| SH-TOOL-1, SH-SAF-1, SH-SAF-2, SH-SAF-5, SH-STY-1 | ShellCheck | lint |
| SH-STY-3, SH-TST-2 | suppression scan, ShellCheck job over every shell file | ci |
| SH-TOOL-2 | shfmt `-d` | lint |
| SH-MOD-1 | line-count check, rubric | ci, review |
| SH-MOD-2, SH-MOD-3, SH-PRE-*, SH-SAF-3, SH-SAF-4, SH-STY-2, SH-TST-1 | rubric | review |
