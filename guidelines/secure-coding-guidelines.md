# Secure coding guidelines

> The security rules every language guideline builds on. Read by every implementer and verifier session, human or agent, working on code that crosses a trust boundary, including the verifier sessions checking security.

**Version:** 0.3.0 (2026-10-09). Base: [common coding guidelines](common-coding-guidelines.md). Projects map these rules to their verification standard (for example [OWASP ASVS 5.0](https://owasp.org/www-project-application-security-verification-standard/)) in their project profile.

## 1. Rules

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| SEC-1 | Input from every trust boundary (network, file, plugin, foreign callback, another tenant's data) must be parsed into a typed value once, rejected on the first violation with a reason code, and passed inward only as the typed value | P-9 | [lint] schema validation in contracts ([PB-SAF](protobuf-coding-guidelines.md)); [test] contract and fuzz tests |
| SEC-2 | Lengths and counts read from input must be bounded before any allocation | P-2, P-9 | [lint] per language; [test] fuzzing |
| SEC-3 | Cryptography must come from vetted libraries only. Primitives, modes, padding and random number generation must never be hand-written. Every security-relevant random value must come from a CSPRNG | P-9 | [lint] gosec `G401`–`G505`, `G404`; ESLint `Math.random` ban; ruff `S311`; [review] R-12a |
| SEC-4 | SQL must be parameterised; a query must never be built by string formatting from input | P-9 | [lint] gosec `G201`, `G202`; ruff `S608` |
| SEC-5 | A file path built from input must be cleaned and confined to its root directory | P-9 | [lint] gosec `G304`, `G305`; [review] R-7c |
| SEC-6 | A subprocess must be started with an argument vector, never through a shell with interpolated input | P-9 | [lint] gosec `G204`; ruff `S602`, `S604`, `S605` |
| SEC-7 | Secrets (keys, credentials, tokens) must not appear in code, configuration files, flags, environment variables, logs, test fixtures or built artefacts | P-8 | [lint] gosec `G101`, ruff `S105`–`S107`; [ci] secret scan |
| SEC-8 | Logs, span attributes and baggage must not carry personal data, credentials, secrets or whole requests (OBS-12). A type that holds such values must redact itself when formatted | P-1 | [review] R-6a, R-6b; [test] log scan |
| SEC-9 | The code must fail closed: a missing permission, an unverifiable signature or an unavailable required component refuses the operation | P-4 | [test] |
| SEC-10 | An error returned to a client must carry a status and a stable reason code, never an internal message, path or stack | P-4 | [review] R-5b; [test] contract tests |
| SEC-11 | Unicode bidirectional-control characters must be rejected in source ([CVE-2021-42574](https://nvd.nist.gov/vuln/detail/CVE-2021-42574)) | P-10 | [lint] bidichk; [ci] |
| SEC-12 | A dependency must be pinned with a hash or a lockfile, pass a licence check and a vulnerability scan on reachable code before merge | P-7 | [ci] |
| SEC-13 | Every call that crosses a process boundary must carry a deadline | P-2 | [review] R-3c; [lint] per language |

## 2. Rule-to-enforcer map

| Rule | Check | Kind |
|---|---|---|
| SEC-1, SEC-2 | schema validation, fuzz targets, contract tests | lint, test |
| SEC-3 to SEC-7, SEC-11 | gosec, ruff `S` rules, ESLint restrictions, secret scan, bidichk | lint, ci |
| SEC-3, SEC-5 | rubric questions R-12a, R-7c | review |
| SEC-8, SEC-10 | log scan, contract tests, rubric questions R-6a, R-6b, R-5b | test, review |
| SEC-9 | tests for the denied, unverifiable and unavailable cases | test |
| SEC-12 | lockfile verification, licence gate, vulnerability scan | ci |
| SEC-13 | deadline lint rules per language (see the language files), rubric question R-3c | lint, review |
