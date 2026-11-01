# TypeScript coding guidelines

> Rules for TypeScript code in browsers and Node.js. Read by every implementer and verifier session, human or agent, working on TypeScript code, after the [common coding guidelines](common-coding-guidelines.md).

**Version:** 0.3.0 (2026-10-09).

## 1. Tools

| Id | Rule | Enforcer |
|---|---|---|
| TS-TOOL-1 | TypeScript, ESLint, typescript-eslint and Prettier are exact pins per project. The TypeScript pin must lie inside the range typescript-eslint supports (`>=4.8.4 <6.1.0` on 2026-10-09, so 6.0.3 stays until that range includes 7.x; [dependency versions](https://typescript-eslint.io/users/dependency-versions/)) | [ci] |
| TS-TOOL-2 | Baselines: [`configs/typescript/`](../configs/typescript/) (`tsconfig.base.json`, `eslint.config.js`, `prettier.config.js`). Every TypeScript project in a repository extends the same base | [ci] |
| TS-TOOL-3 | A typescript-eslint version change is a baseline change under GEN-19 and needs the owner's approval: `strict-type-checked` is outside semver ([shared configs](https://typescript-eslint.io/users/configs/)) | [review] R-T6c |
| TS-TOOL-4 | Code run directly by Node uses type stripping and needs Node 24.12.0 or later ([Node TypeScript](https://nodejs.org/api/typescript.html)) | [ci] `engines` |
| TS-TOOL-5 | Mutation testing (GEN-17, DATA-9) uses StrykerJS: `@stryker-mutator/core` and the runner plugin for the project's test framework (`@stryker-mutator/vitest-runner` or `@stryker-mutator/jest-runner`), exact pins at one version (10.1.1 on 2026-11-01, [npm](https://www.npmjs.com/package/@stryker-mutator/core); its `engines` field asks for Node 22.0.0 or later). CI runs `stryker run` on each module listed under critical paths in the project profile, with `mutate` set to the changed line ranges of that module's non-test files (`<file>:<start>-<end>`), `ignorers` and `mutator.excludedMutations` empty, and the `json` reporter ([configuration](https://stryker-mutator.io/docs/stryker-js/configuration/), [Vitest runner](https://stryker-mutator.io/docs/stryker-js/vitest-runner/) on 2026-11-01). Every mutant on a changed line with status `Survived` or `NoCoverage` must be killed by a new test or recorded as equivalent with a one-line reason. `thresholds.break` comes from the process guidelines. A `// Stryker disable` comment ([disable mutants](https://stryker-mutator.io/docs/stryker-js/disable-mutants/) on 2026-11-01) is an inline suppression under GEN-7 and must not be used | [lint] `no-warning-comments` (`stryker disable`); [ci] `stryker run` on changed lines of critical-path modules; [review] R-T4, R-D9 |
| TS-TOOL-6 | GEN-18 in TypeScript: the project's package manager must refuse every package version published less than 30 days ago, through its committed setting: npm 11.10.0 or later, `min-release-age=30` (days) in `.npmrc` with `before` not set, since `before` wins over it ([npm config](https://docs.npmjs.com/cli/v12/using-npm/config), [v11.10.0](https://github.com/npm/cli/releases/tag/v11.10.0)); pnpm, `minimumReleaseAge: 43200` (minutes) in `pnpm-workspace.yaml` with `minimumReleaseAgeIgnoreMissingTime: false` and `minimumReleaseAgeStrict` not `false` ([pnpm settings](https://pnpm.io/settings/dependency-resolution)); Yarn, `npmMinimalAgeGate: "30d"` in `.yarnrc.yml` ([yarnrc](https://yarnpkg.com/configuration/yarnrc)); Bun, `minimumReleaseAge = 2592000` (seconds) under `[install]` in `bunfig.toml` ([bun install](https://bun.com/docs/pm/cli/install)), all on 2026-11-01. An entry of the exclusion list (`min-release-age-exclude`, `minimumReleaseAgeExclude`, `npmPreapprovedPackages`, `minimumReleaseAgeExcludes`) is allowed only for a package that a security advisory names, as an exact version where the manager accepts one, with a comment beside it that names the advisory. A lockfile can be written without that setting, so CI also checks each package the change adds to a dependency field of a `package.json`: the registry's metadata for the version the lockfile resolves ([`npm view <name> time`](https://docs.npmjs.com/cli/v12/commands/npm-view) on 2026-11-01) must exist and give a publish time at least 30 days before the date of the change. A change that names the security advisory it fixes is exempt from the 30-day floor only: a package or version not found still fails, and the licence and one-line reason of GEN-18 are still required | [ci] package-manager age setting check, registry publish-time check; [review] R-T5a, R-T5b, R-T5c, R-T5d |

## 2. Modularity

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| TS-MOD-1 | ES modules only (`"type": "module"`); no CommonJS, no default exports | P-7 | [lint] `import/no-default-export` or `no-restricted-syntax` |
| TS-MOD-2 | Type-only imports use `import type` | P-7 | [lint] `verbatimModuleSyntax`, `consistent-type-imports` |
| TS-MOD-3 | A feature exposes its API through one `index.ts`; other features import only that file. Allowed import directions are checked by a lint rule | P-7 | [lint] `no-restricted-imports` |
| TS-MOD-4 | Modules have no side effects at import; a side-effect import must be explicit | P-8 | [lint] `noUncheckedSideEffectImports` |
| TS-MOD-5 | Server and service calls go through generated clients from the contracts; hand-written `fetch` to an API is not allowed | P-7 | [lint] `no-restricted-imports`, `no-restricted-globals` |

## 3. Predictability

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| TS-PRE-1 | `strict`, `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`, `noImplicitOverride`, `noImplicitReturns`, `noPropertyAccessFromIndexSignature`, `noFallthroughCasesInSwitch` must be on ([TSConfig](https://www.typescriptlang.org/tsconfig/)) | P-4 | [lint] `tsc --noEmit` |
| TS-PRE-2 | `erasableSyntaxOnly` must be on: no `enum`, no runtime `namespace`, no parameter properties. Closed sets are string-literal unions or `as const` objects | P-4 | [lint] `tsc` |
| TS-PRE-3 | No `any`, no non-null assertions, explicit return types on exported functions | P-4 | [lint] `strictTypeChecked`, `no-explicit-any`, `explicit-module-boundary-types` |
| TS-PRE-4 | `switch` on a union is exhaustive, ending in an `assertNever` check | P-4 | [lint] `switch-exhaustiveness-check` |
| TS-PRE-5 | Every promise is awaited or returned; a fire-and-forget call is not allowed | P-3 | [lint] `no-floating-promises` (`ignoreVoid: false`), `no-misused-promises` |
| TS-PRE-6 | Every async function or method that performs network, file or IPC I/O, reads a stream, waits on a timer or awaits inside a loop takes an `AbortSignal` (as a parameter or an options field) and passes it to every call it awaits that accepts one. Every listener, timer and subscription is removed when its owner is disposed | P-1, P-3 | [review] R-3h |
| TS-PRE-7 | Errors are typed: throw `Error` subclasses only, and `catch` narrows `unknown` before use | P-4 | [lint] `only-throw-error`, `use-unknown-in-catch-callback-variable` |
| TS-PRE-8 | Data from outside the program (network, storage, `postMessage`) is parsed by a schema or generated decoder before use | P-9 | [review] R-7a |
| TS-PRE-9 | One telemetry module owns the OpenTelemetry SDK, exporters and propagators. Other modules receive a logger and tracer from it and never import `@opentelemetry/sdk-*` or `@opentelemetry/exporter-*` (OBS-2) | P-7 | [lint] `no-restricted-imports` |
| TS-PRE-10 | Uncaught errors and unhandled rejections (`error` and `unhandledrejection` events) are reported once through the telemetry module with a reason code (OBS-6) | P-4 | [review] R-11m, R-11h |
| TS-PRE-11 | DATA-1 in TypeScript: a function whose result can lead to a destructive operation returns a discriminated union that tells apart complete, empty, partial and failed (for example `{ kind: "complete"; items }`, `{ kind: "partial"; items; reason }`, `{ kind: "failed"; error }`, with empty a complete result without items). A read that pages or can stop early reports whether it reached the end separately from its items, so a partial result is never returned as a shorter complete one. These are lint findings: an empty block; a `catch` without an error binding; a promise rejection handler (`.catch`, the second argument of `.then`) without a parameter; a caught error or rejection parameter that is never used; and a promise neither awaited nor returned, also one discarded with `void` ([`no-empty`](https://eslint.org/docs/latest/rules/no-empty), [`preserve-caught-error`](https://eslint.org/docs/latest/rules/preserve-caught-error), [`no-unused-vars`](https://typescript-eslint.io/rules/no-unused-vars/), [`no-floating-promises`](https://typescript-eslint.io/rules/no-floating-promises/) on 2026-11-01). `no-empty` passes a block that holds only a comment, so the unused-error check is what finds `catch (error) { /* ignore */ }`. A handler that uses the error and still returns empty, zero or a default value is a defect that R-D1b finds | P-13, P-4 | [lint] `no-empty` (`allowEmptyCatch: false`), `no-restricted-syntax` (`CatchClause[param=null]`, rejection handlers without a parameter), `preserve-caught-error` (`requireCatchParameter: true`), `@typescript-eslint/no-unused-vars` (`caughtErrors: "all"`), `@typescript-eslint/no-floating-promises` (`ignoreVoid: false`); [review] R-D1a, R-D1b |

## 4. Safety

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| TS-SAF-1 | No `eval`, `new Function`, `innerHTML` or computed dynamic `import()`; pages run under a strict Content Security Policy: `script-src` with a nonce or hash source and `'strict-dynamic'`, no `'unsafe-eval'`, `'unsafe-inline'` only beside a nonce or hash (where browsers ignore it), `object-src 'none'` and `base-uri 'none'` ([strict CSP](https://web.dev/articles/strict-csp) on 2026-11-01) | P-9 | [lint] `no-eval`, `no-new-func`, `no-restricted-properties`, `no-restricted-syntax`; [review] R-12c |
| TS-SAF-2 | Client code holds no secrets and no server-side decision logic. Session tokens live in `HttpOnly` cookies or memory, never in `localStorage` or `sessionStorage`; code never reads `document.cookie` | P-1 | [lint] `no-restricted-globals`, `no-restricted-properties`; [ci] bundle scan |
| TS-SAF-3 | `Math.random` is not used for security-relevant values; use `crypto.getRandomValues` | P-9 | [lint] `no-restricted-properties` |
| TS-SAF-4 | Trace headers (`traceparent`, `tracestate`, `baggage`) are sent only to the project's own origins, listed in the telemetry module (for OpenTelemetry web, `propagateTraceHeaderCorsUrls`); never to a third party (OBS-11, OBS-12) | P-9 | [review] R-11n |

## 5. Style

| Id | Rule | Enforcer |
|---|---|---|
| TS-STY-1 | Layout is Prettier output; ESLint runs with `--max-warnings 0` | [lint] |
| TS-STY-2 | `camelCase` values and functions, `PascalCase` types, `UPPER_SNAKE_CASE` module constants | [lint] `naming-convention` |
| TS-STY-3 | No `console`; logging goes through the project's telemetry module | [lint] `no-console` |
| TS-STY-4 | `readonly` and `as const` by default for data not meant to change | [lint] `prefer-readonly` |

## 6. Testing

| Id | Rule | Enforcer |
|---|---|---|
| TS-TST-1 | Tests use fake timers or an injected clock; they never wait on wall time | [lint] `no-restricted-syntax` (`setTimeout` or `setInterval` inside `new Promise`), `no-restricted-imports` (`node:timers/promises`, `timers/promises`) in test files; [review] R-10 |
| TS-TST-2 | Each test is independent of order and leaves no global listener, timer or mock behind. The test configuration sets, for Vitest, `sequence.shuffle: true`, `restoreMocks: true`, `unstubGlobals: true` and `unstubEnvs: true` ([config](https://vitest.dev/config/), [sequence](https://vitest.dev/config/sequence)); for Jest, `randomize: true` and `restoreMocks: true` ([configuration](https://jestjs.io/docs/configuration)), all on 2026-11-01 | [ci] test configuration check; [review] R-8c |
| TS-TST-3 | GEN-14 in TypeScript: tests run with Vitest or Jest, never `node:test`. A skipped, focused, todo or commented-out test or suite (`.skip`, an `x` prefix, `.only`, `.todo`, `context.skip()`, a `skip`, `only` or `todo` option) is a lint finding (rules of [`@vitest/eslint-plugin`](https://github.com/vitest-dev/eslint-plugin-vitest) 1.6.28, which also match Jest's global `it`, `test` and `describe`; checked by a run on 2026-11-01). The platform exception of GEN-11 is written as Vitest's `test.skipIf(<condition>)` or `test.runIf(<condition>)` (alias `it`) whose condition reads only `process.platform` or `process.arch`, with a comment beside it that cites a tracked ID ([test API](https://vitest.dev/api/test) on 2026-11-01); Jest has no conditional skip, so a Jest project records such an exception as a `guideline: TS-TST-3` entry in `lint-suppressions.yaml` (common §6). CI fails on: a `skipIf` or `runIf` whose condition reads anything else or that has no such comment; `allowOnly` or `passWithNoTests` in a test configuration; an `exclude` (Vitest) or `testPathIgnorePatterns` (Jest) entry that matches a `*.test.ts` or `*.spec.ts` file; and, in the CI job that runs the test suite, a test-selecting argument: for Vitest a positional filter, `-t`/`--testNamePattern`, `--exclude`, `-p`/`--project`, `--changed`, `--passWithNoTests`, `--allowOnly` or `vitest related` ([CLI](https://vitest.dev/guide/cli)); for Jest a positional pattern, `--testPathPatterns`, `--testPathIgnorePatterns`, `--runTestsByPath`, `--testMatch`, `-o`/`--onlyChanged`, `--changedSince`, `--changedFilesWithAncestor`, `--lastCommit`, `--findRelatedTests`, `-f`/`--onlyFailures`, `-t`/`--testNamePattern`, `--selectProjects`, `--ignoreProjects`, `--projects` or `--passWithNoTests` ([CLI](https://jestjs.io/docs/cli)), both on 2026-11-01. `--shard` is allowed only when CI runs every shard | [lint] `vitest/no-disabled-tests`, `vitest/no-focused-tests`, `vitest/no-commented-out-tests`, `vitest/warn-todo`, `vitest/no-import-node-test`; [ci] pattern scan; [review] R-T1 |
| TS-TST-4 | GEN-15 in TypeScript: the body of every test calls `expect` or `assert`, or an assertion function the project profile lists and adds to `assertFunctionNames`. A test without one, an `expect` without a matcher, an `expect` outside a test and an `expect` inside a conditional are lint findings ([`expect-expect`](https://github.com/vitest-dev/eslint-plugin-vitest/blob/main/docs/rules/expect-expect.md) and the plugin's [rule list](https://github.com/vitest-dev/eslint-plugin-vitest) on 2026-11-01). A test whose only assertion is `expect(…).not.toThrow()` on a call that cannot throw is a defect that R-T2 finds | [lint] `vitest/expect-expect`, `vitest/valid-expect`, `vitest/no-standalone-expect`, `vitest/no-conditional-expect`; [review] R-T2 |

## 7. Rule-to-enforcer map

| Rules | Check | Kind |
|---|---|---|
| TS-PRE-1, TS-PRE-2, TS-MOD-2, TS-MOD-4 | `tsc --noEmit` with the base `tsconfig` | lint |
| TS-PRE-3 to TS-PRE-5, TS-PRE-7, TS-PRE-9, TS-PRE-11, TS-MOD-1, TS-MOD-3, TS-MOD-5, TS-SAF-1 to TS-SAF-3, TS-STY-*, TS-TOOL-5 | ESLint `strictTypeChecked` plus restrictions (`no-empty`, `preserve-caught-error`, `no-unused-vars`, `no-warning-comments`) | lint |
| TS-TST-1, TS-TST-3, TS-TST-4 | ESLint test-file block: `@vitest/eslint-plugin` rules, wall-time restrictions | lint |
| TS-TOOL-* | pinned `package.json`, base config check, `stryker run` on changed lines of critical-path modules, package-manager age setting check, registry publish-time check | ci |
| TS-TST-2, TS-TST-3 | test configuration check, skip and selection pattern scan | ci |
| TS-TOOL-3, TS-TOOL-5, TS-TOOL-6, TS-PRE-6, TS-PRE-8, TS-PRE-10, TS-PRE-11, TS-SAF-1, TS-SAF-4, TS-TST-* | rubric questions R-3h, R-7a, R-8c, R-10, R-11h, R-11m, R-11n, R-12c, R-D1a, R-D1b, R-D9, R-T1, R-T2, R-T4, R-T5a to R-T5d, R-T6c | review |
