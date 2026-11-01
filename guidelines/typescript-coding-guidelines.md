# TypeScript coding guidelines

> Rules for TypeScript code in browsers and Node.js. Read by every implementer and verifier session, human or agent, working on TypeScript code, after the [common coding guidelines](common-coding-guidelines.md).

**Version:** 0.3.0 (2026-10-09).

## 1. Tools

| Id | Rule | Enforcer |
|---|---|---|
| TS-TOOL-1 | TypeScript, ESLint, typescript-eslint and Prettier are exact pins per project. The TypeScript pin must lie inside the range typescript-eslint supports (`>=4.8.4 <6.1.0` on 2026-10-09, so 6.0.3 stays until that range includes 7.x; [dependency versions](https://typescript-eslint.io/users/dependency-versions/)) | [ci] |
| TS-TOOL-2 | Baselines: [`configs/typescript/`](../configs/typescript/) (`tsconfig.base.json`, `eslint.config.js`, `prettier.config.js`). Every TypeScript project in a repository extends the same base | [ci] |
| TS-TOOL-3 | A typescript-eslint version change is a baseline change under GEN-19 and needs the owner's approval: `strict-type-checked` is outside semver ([shared configs](https://typescript-eslint.io/users/configs/)) | [review] |
| TS-TOOL-4 | Code run directly by Node uses type stripping and needs Node 24.12.0 or later ([Node TypeScript](https://nodejs.org/api/typescript.html)) | [ci] `engines` |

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
| TS-PRE-5 | Every promise is awaited or returned; a fire-and-forget call is not allowed | P-3 | [lint] `no-floating-promises`, `no-misused-promises` |
| TS-PRE-6 | Every long-running async operation takes an `AbortSignal`, and every listener, timer and subscription is removed when its owner is disposed | P-1, P-3 | [review] |
| TS-PRE-7 | Errors are typed: throw `Error` subclasses only, and `catch` narrows `unknown` before use | P-4 | [lint] `only-throw-error`, `use-unknown-in-catch-callback-variable` |
| TS-PRE-8 | Data from outside the program (network, storage, `postMessage`) is parsed by a schema or generated decoder before use | P-9 | [review] |
| TS-PRE-9 | One telemetry module owns the OpenTelemetry SDK, exporters and propagators. Other modules receive a logger and tracer from it and never import `@opentelemetry/sdk-*` or `@opentelemetry/exporter-*` (OBS-2) | P-7 | [lint] `no-restricted-imports` |
| TS-PRE-10 | Uncaught errors and unhandled rejections (`error` and `unhandledrejection` events) are reported once through the telemetry module with a reason code (OBS-6) | P-4 | [review] |

## 4. Safety

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| TS-SAF-1 | No `eval`, `new Function`, `innerHTML` or computed dynamic `import()`; pages run under a strict Content Security Policy | P-9 | [lint] `no-eval`, `no-new-func`, `no-restricted-properties`, `no-restricted-syntax` |
| TS-SAF-2 | Client code holds no secrets and no server-side decision logic. Session tokens live in `HttpOnly` cookies or memory, never in `localStorage` or `sessionStorage`; code never reads `document.cookie` | P-1 | [lint] `no-restricted-globals`, `no-restricted-properties`; [ci] bundle scan |
| TS-SAF-3 | `Math.random` is not used for security-relevant values; use `crypto.getRandomValues` | P-9 | [lint] `no-restricted-properties` |
| TS-SAF-4 | Trace headers (`traceparent`, `tracestate`, `baggage`) are sent only to the project's own origins, listed in the telemetry module (for OpenTelemetry web, `propagateTraceHeaderCorsUrls`); never to a third party (OBS-11, OBS-12) | P-9 | [review] |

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
| TS-TST-1 | Tests use fake timers or an injected clock; they never wait on wall time | [review] |
| TS-TST-2 | Each test is independent of order and leaves no global listener, timer or mock behind | [review] |

## 7. Rule-to-enforcer map

| Rules | Check | Kind |
|---|---|---|
| TS-PRE-1, TS-PRE-2, TS-MOD-2, TS-MOD-4 | `tsc --noEmit` with the base `tsconfig` | lint |
| TS-PRE-3 to TS-PRE-5, TS-PRE-7, TS-PRE-9, TS-MOD-1, TS-MOD-3, TS-MOD-5, TS-SAF-1 to TS-SAF-3, TS-STY-* | ESLint `strictTypeChecked` plus restrictions | lint |
| TS-TOOL-* | pinned `package.json`, base config check | ci |
| TS-PRE-6, TS-PRE-8, TS-PRE-10, TS-SAF-4, TS-TST-* | rubric | review |
