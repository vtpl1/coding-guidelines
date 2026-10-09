# Observability coding guidelines

> The observability rules every language guideline builds on: logs, metrics, traces and health. Read by authors of any code that runs as a service or a long-lived process, by operators who write its dashboards and alerts, and by every reviewer using the rubric.

**Version:** 0.2.0 (draft, 2026-10-09). Base: [common coding guidelines](common-coding-guidelines.md), principle P-11. Projects record their telemetry schema (log keys, metric names, span names, reason codes) in their project profile.

## 1. Why observability belongs to predictability

Predictable code states its bounds, owners, lifetimes and failure classes (P-1 to P-4). Observable code lets an operator see each of them in production without a debugger: how full a bound is, how many tasks a scope owns, which reason code a failure carried and which request it belonged to. The rules below make every predictability rule visible, and keep the telemetry itself bounded and modular.

## 2. Rules

### 2.1 Telemetry as a contract

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| OBS-1 | Every log event name and key, metric name, unit and label, span name and reason code must be listed in the project's telemetry schema. Renaming or removing one is a breaking change to dashboards and alerts and follows the project's API versioning | P-7 | [review]; [test] schema check |
| OBS-2 | Logger, tracer provider and meter provider must be passed in (P-8). Only the program's entry point sets global providers and propagators and chooses exporters; a library never configures an exporter | P-8 | [lint] per language file |
| OBS-3 | Names and units must follow the [OpenTelemetry semantic conventions](https://opentelemetry.io/docs/specs/semconv/) where one exists. Units are SI base units (seconds, bytes) stated in the instrument's metadata; durations are histograms, never averages; a counter only increases | P-6 | [review] |

### 2.2 Logs

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| OBS-4 | Log records must be structured: a static message plus typed key-value attributes with keys from the schema. A value is never formatted into the message | P-5 | [lint] per language file |
| OBS-5 | Levels must have fixed meanings. **ERROR**: an operation failed and was not recovered; someone may have to act. **WARN**: degraded but handled (retry, fallback, drop at a bound). **INFO**: lifecycle and state changes (start, ready, configuration loaded, shutdown, role change). **DEBUG**: diagnosis only, off by default in production. A rejected client input is not an ERROR | P-4 | [review] |
| OBS-6 | An error must be logged once, by the code that handles it (stops propagating it). Code that returns an error adds context to it and does not log it | P-4 | [review] |
| OBS-7 | A log record emitted inside a trace must carry its trace ID and span ID ([OpenTelemetry logs data model](https://opentelemetry.io/docs/specs/otel/logs/data-model/)) | P-5 | [test] |

### 2.3 Metrics

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| OBS-8 | Every service must export the four golden signals (latency, traffic, errors, saturation) for each request type it serves ([Google SRE book, ch. 6](https://sre.google/sre-book/monitoring-distributed-systems/)). Errors are labelled by reason code (P-4), never by message | P-4 | [review]; [test] OBS-17 |
| OBS-9 | Every bound of P-2 must be visible: each queue, pool and buffer exports its depth and capacity, and a counter for each full-policy action (drop, reject, time blocked). Each task scope of P-3 exports its in-flight count | P-2, P-3 | [review] |
| OBS-10 | A metric label value must come from a closed set. Identifiers (user, request, session, device, file path, raw URL, error message) must never be label values ([Prometheus: labels](https://prometheus.io/docs/practices/naming/#labels)); per-entity detail belongs in logs and traces | P-2 | [review] |

### 2.4 Traces

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| OBS-11 | Trace context must cross every process boundary (RPC, HTTP, message queue) in [W3C Trace Context](https://www.w3.org/TR/trace-context/) headers (`traceparent`, `tracestate`), injected and extracted by the transport layer, not by each handler | P-3 | [review]; [test] |
| OBS-12 | Baggage and span attributes must not carry personal data, credentials or secrets: baggage travels to every downstream service (SEC-8). Inbound trace context and baggage from outside the trust boundary are untrusted input (SEC-1) | P-9 | [review] |
| OBS-13 | Each inbound request and each outbound call must have one span. Span names come from a closed set (route template, RPC method), never a raw URL or an identifier. A span is ended on every path and records an error with its reason code | P-1, P-2 | [lint] per language file |

### 2.5 Health, lifecycle and debug access

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| OBS-14 | A service must expose liveness and readiness separately. Liveness reports only whether the process can make progress and never checks a dependency; readiness reports whether it can serve now. Shutdown first reports not-ready, then drains ([Kubernetes probes](https://kubernetes.io/docs/concepts/configuration/liveness-readiness-startup-probes/), [gRPC health checking](https://grpc.io/docs/guides/health-checking/)) | P-3 | [test] |
| OBS-15 | At start a program must emit one INFO record and a build-information metric with its version, commit and toolchain version, and log its effective configuration with secrets redacted (SEC-7, SEC-8) | P-5 | [review] |
| OBS-16 | Debug and profiling endpoints (profilers, variable dumps, admin handlers) must be served on a separate listener bound to loopback or behind authentication, never on the public listener | P-9 | [lint] per language file; [review] |

### 2.6 Bounded, tested telemetry

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| OBS-17 | A signal an alert or runbook depends on (a metric, a reason code, a lifecycle log event) must have a test that asserts it is emitted, through an in-memory exporter or handler, never by parsing text output | P-5 | [test] |
| OBS-18 | Telemetry must not change the work it observes. A path that runs per item (frame, packet, row) must not log per item; it counts, and logs a state change once or at a bounded rate with a counter of suppressed records. Export queues are bounded and drop with a counter; exporting never blocks the work | P-2 | [review]; [test] benchmarks |

## 3. Rule-to-enforcer map

| Rule | Check | Kind |
|---|---|---|
| OBS-2, OBS-4, OBS-13, OBS-16 | sloglint, spancheck, forbidigo, depguard, gosec `G108`; ruff `LOG`, `G`; ESLint `no-console`, `no-restricted-imports` | lint |
| OBS-1 | telemetry schema check in CI | test |
| OBS-7, OBS-8, OBS-11, OBS-14, OBS-17 | in-memory exporter tests, health tests | test |
| OBS-3, OBS-5, OBS-6, OBS-9, OBS-10, OBS-12, OBS-15, OBS-18 | rubric question 11 | review |

Per-language rules that implement these: [Go §3.3](go-coding-guidelines.md#33-logging-metrics-and-tracing), CPP-PRE-9, CPP-PRE-10, TS-PRE-9, TS-PRE-10, TS-SAF-4, PY-PRE-9, SH-PRE-8, SH-SAF-4, PB-PRE-9 to PB-PRE-11.
