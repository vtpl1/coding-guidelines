# Baseline configurations

Organisation-wide lint and format baselines. Each non-obvious setting cites the rule ID it enforces. A project may tighten a baseline; it must not loosen one without a `lint-suppressions.yaml` entry (common §5, §6). Inline suppressions are not used (GEN-7).

| File | Tool and version | Rules enforced | How a project extends it |
|---|---|---|---|
| [`go/.golangci.yml`](go/.golangci.yml) | golangci-lint v2.14.0 (config `version: "2"`, `run.go: "1.27"`) | GEN-2, GEN-3, GEN-4, GEN-7, GEN-8, GEN-14 (GO-TST-9), GO-TOOL-4, GO-MOD-1, GO-MOD-3, GO-MOD-5, GO-MOD-7, GO-MOD-8, GO-MOD-12, GO-MOD-18, GO-MOD-19, GO-MOD-21, GO-MOD-22, GO-PRE-1 to GO-PRE-5, GO-PRE-7, GO-PRE-9, GO-PRE-13 to GO-PRE-15, GO-PRE-17, GO-PRE-18, GO-PRE-20, GO-PRE-22 to GO-PRE-26, GO-PRE-29, GO-PRE-31, GO-SAF-2, GO-SAF-3, GO-SAF-4, GO-SAF-7 to GO-SAF-10, GO-PERF-1, GO-PERF-3, GO-STY-*, GO-TST-2, GO-TST-3, GO-TST-7, GO-TST-9, DATA-1 (GO-PRE-31), SEC-3 to SEC-7, SEC-11, OBS-2, OBS-4, OBS-13, OBS-16 | Copy to the module root; add project depguard rules (GO-MOD-4), `wrapcheck.ignore-package-globs` and `goimports.local-prefixes` for the project's module path |
| [`go/.golangci.hot.yml`](go/.golangci.hot.yml) | golangci-lint v2.14.0 | GO-PERF-2 | Copy; run as a second pass over the hot packages from the boundaries file: `golangci-lint run -c .golangci.hot.yml ./internal/<hot>/...` |
| [`cpp/.clang-format`](cpp/.clang-format) | clang-format 22.1.8 | CPP-STY-2, GEN-8, GEN-10 | Copy to the repository root |
| [`cpp/.clang-tidy`](cpp/.clang-tidy) | clang-tidy 22.1.8 | GEN-2, GEN-9, CPP-MOD-2, CPP-MOD-4, CPP-PRE-1 to CPP-PRE-8, CPP-PRE-11, CPP-SAF-1, CPP-SAF-2, CPP-SAF-3 (`.at()` check), CPP-SAF-7, CPP-STY-1, CPP-STY-3, DATA-1 (CPP-PRE-11) | Copy to the repository root; adjust `HeaderFilterRegex` to the project layout |
| [`cpp/hardening.cmake`](cpp/hardening.cmake) | CMake 3.25+, GCC, Clang, MSVC | CPP-TOOL-1, CPP-TOOL-3, CPP-PRE-8 (`-Wswitch-enum`), CPP-SAF-3, CPP-SAF-4, CPP-SAF-5 | `include(<path>/hardening.cmake)` then `apply_baseline_hardening(<target>)` per target |
| [`typescript/tsconfig.base.json`](typescript/tsconfig.base.json) | TypeScript 6.0.3 | TS-PRE-1, TS-PRE-2, TS-MOD-2, TS-MOD-4 | `"extends": "<path>/tsconfig.base.json"`; override `module`/`moduleResolution` for Node (`nodenext`) |
| [`typescript/eslint.config.js`](typescript/eslint.config.js) | ESLint 10.12.0, typescript-eslint 8.71.0, @vitest/eslint-plugin 1.6.27 | GEN-2, GEN-3, GEN-7, GEN-14 (TS-TST-3), GEN-15 (TS-TST-4), TS-TOOL-5 (`stryker disable` comments), TS-MOD-1, TS-MOD-2, TS-MOD-5, TS-PRE-3 to TS-PRE-5, TS-PRE-7, TS-PRE-9, TS-PRE-11, TS-SAF-1 to TS-SAF-3, TS-STY-2 to TS-STY-4, TS-TST-1, TS-TST-3, TS-TST-4, DATA-1 (TS-PRE-11), SEC-7 | `import baseline from "<path>/eslint.config.js"` and `export default defineConfig([...baseline, { … }])`; add TS-MOD-3 feature-boundary patterns to `no-restricted-imports`; turn the TS-PRE-9 pattern off for the telemetry module's files only; pin `@vitest/eslint-plugin` exactly (it is imported by the baseline, also in Jest projects); add project assertion helpers to `vitest/expect-expect` `assertFunctionNames` (TS-TST-4) |
| [`typescript/prettier.config.js`](typescript/prettier.config.js) | Prettier 3.9.9 | TS-STY-1, GEN-8, GEN-10 | `import base from "<path>/prettier.config.js"; export default { ...base }` |
| [`python/ruff.toml`](python/ruff.toml) | ruff 0.16.10 | GEN-2, GEN-7, GEN-8, PY-MOD-2, PY-MOD-3, PY-PRE-1 to PY-PRE-4, PY-PRE-7, PY-PRE-9, PY-SAF-*, PY-STY-1 to PY-STY-3, PY-STY-5, SEC-3 to SEC-7 | `extend = "<path>/ruff.toml"` in the project's `ruff.toml` (or `[tool.ruff]`); run `ruff check --ignore-noqa` |
| [`python/mypy.ini`](python/mypy.ini) | mypy 2.4.0 | PY-PRE-1, PY-PRE-8, GEN-7 | Copy; add per-module sections for untyped third-party packages |
| [`shell/.shellcheckrc`](shell/.shellcheckrc) | ShellCheck v0.11.0 | SH-TOOL-1, SH-PRE-1, SH-MOD-3, SH-SAF-1, SH-SAF-2, SH-SAF-5, SH-STY-1 | Copy to the repository root |
| [`shell/shfmt.editorconfig`](shell/shfmt.editorconfig) | shfmt v3 (`-i 2 -ci -bn`) | SH-TOOL-2, SH-STY-1 | Merge the `[*.sh]` section into the repository `.editorconfig` |
| [`protobuf/buf.yaml`](protobuf/buf.yaml) | buf v1.73.0 (config `version: v2`) | GEN-7, PB-MOD-1, PB-MOD-2, PB-PRE-1, PB-PRE-2, PB-PRE-4, PB-STY-1, PB-STY-2, PB-SAF-1 (once `deps` is enabled) | Copy to the contract repository root; set `modules[].path`; enable the protovalidate dependency (PB-SAF-1) |

## Rules no baseline file can express

- GEN-2 function length in Python (no ruff rule counts lines) and cognitive complexity in TypeScript (ESLint core has cyclomatic `complexity` only): [review].
- PY-STY-5 `print` allowed in `main()` only: ruff `T20` bans it everywhere; a project adds a per-file ignore for its entry-point modules.
- GEN-7 for ruff: `# noqa` cannot be disabled in configuration; CI passes `--ignore-noqa`.
