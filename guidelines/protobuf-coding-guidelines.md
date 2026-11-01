# Protobuf coding guidelines

> Rules for `.proto` contracts and the gRPC and Connect services built on them. Read by every implementer and verifier session, human or agent, working on a contract, after the [common coding guidelines](common-coding-guidelines.md).

**Version:** 1.0.0 (2026-11-01). Bases: [protobuf.dev style guide](https://protobuf.dev/programming-guides/style/), [proto best practices](https://protobuf.dev/best-practices/dos-donts/), [AIP-180](https://google.aip.dev/180), [AIP-126](https://google.aip.dev/126).

A contract is the strongest seam in a system (P-7): every rule here keeps it stable and its meaning explicit.

The `[ci]` scans below read the JSON image that `buf build --exclude-imports -o image.json` writes (one entry per field with its `name` and `type`, nested messages included; checked with buf v1.73.0 on 2026-11-01); the project runs them, and v0.4.0 does not ship them. GEN-14, GEN-15 and GEN-17 apply to the tests and code built on a contract through the rows of each language file; a contract itself holds no test and no code to mutate, so DATA-9 does not apply to it either.

## 1. Tools

| Id | Rule | Enforcer |
|---|---|---|
| PB-TOOL-1 | Contracts must be built, linted and checked for breaking changes with buf, pinned per project (v1.73.0 on 2026-11-01, published 2026-09-11, the newest release old enough for GEN-18, [releases](https://github.com/bufbuild/buf/releases)), baseline [`configs/protobuf/buf.yaml`](../configs/protobuf/buf.yaml) | [lint] `buf lint`, `buf breaking`, `buf format -d` |
| PB-TOOL-2 | Every code generator (protobuf-go, connect-go, protobuf-es, protobuf C++, gRPC) must be pinned in `buf.gen.yaml`. A consumer that links a protobuf runtime must pin the same version, because the C++ runtime needs an exact match with its generated code ([version support](https://protobuf.dev/support/version-support/)) | [ci] |
| PB-TOOL-3 | GEN-18 in contracts: a module the change adds to `deps` in `buf.yaml` is a new direct dependency, pinned by the `commit` that `buf.lock` records for it (GEN-12). buf has no setting that refuses a module commit younger than an age. CI checks each `buf.lock` entry the change adds or whose `commit` it changes: `buf registry module info <name>` must succeed (the module exists under that name), and `buf registry module commit info <name>:<commit> --format json` must return a `create_time` at least 30 days before the date of the change. `create_time` is "the time the Commit was pushed to the BSR", set by the registry, not by the author ([`buf.registry.module.v1.Commit`](https://github.com/bufbuild/registry-proto/blob/main/buf/registry/module/v1/commit.proto), [`buf registry module commit info`](https://buf.build/docs/reference/cli/buf/registry/module/commit/info/) on 2026-11-01). Both commands run because the commit lookup does not check the module name (observed in a run of buf v1.73.0 on 2026-11-01, as was the `create_time` key of the JSON output; the check is re-run against each new buf pin). A `deps` entry pins an older commit than the newest as `<name>:<commit>`. A change that names the security advisory it fixes is exempt from the 30-day floor only. A remote plugin the change adds to `buf.gen.yaml` is a new direct dependency as well; it has no CI age check and the verifier session decides it under R-T5 | [ci] BSR module age check; [review] R-T5a, R-T5b, R-T5c, R-T5d |

## 2. Modularity

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| PB-MOD-1 | One buf module per contract repository. Packages are `<org>.<area>.v<N>`; the directory path matches the package | P-6 | [lint] buf `PACKAGE_DIRECTORY_MATCH`, `PACKAGE_VERSION_SUFFIX` |
| PB-MOD-2 | Each RPC has its own request and response messages, named `<Rpc>Request` and `<Rpc>Response`; `google.protobuf.Empty` and shared request types must not be used | P-7 | [lint] buf `RPC_REQUEST_RESPONSE_UNIQUE`, `RPC_REQUEST_STANDARD_NAME`, `RPC_RESPONSE_STANDARD_NAME` |
| PB-MOD-3 | Wire messages and storage messages must be separate types | P-7 | [review] R-16a |
| PB-MOD-4 | A consumer that copies contract files must check them against the source by hash in CI | P-7 | [ci] |

## 3. Predictability

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| PB-PRE-1 | Contracts must pass `buf breaking` against the last released tag, with category `FILE` or, at minimum, `WIRE_JSON` ([buf breaking](https://buf.build/docs/breaking/rules/)) | P-7 | [lint] buf breaking |
| PB-PRE-2 | A field number or enum value must never be reused. A deleted field or value must have its number and name `reserved` in the same change | P-4 | [lint] buf breaking (`FIELD_SAME_NAME`, `RESERVED_MESSAGE_NO_DELETE`, `RESERVED_ENUM_NO_DELETE`; under `FILE` also `FIELD_NO_DELETE`, `ENUM_VALUE_NO_DELETE`; under `WIRE_JSON` the `_NO_DELETE_UNLESS_NUMBER_RESERVED` and `_NO_DELETE_UNLESS_NAME_RESERVED` rules); [review] R-16b |
| PB-PRE-3 | Within a major version a field must not be renamed (also through `json_name`), retyped (even wire-compatibly), changed in cardinality (singular, `optional`, `repeated`, map), moved into or out of a `oneof`, or changed in default or meaning, and an enum value must not be renamed. Such a change needs a new `v<N+1>` package ([AIP-180](https://google.aip.dev/180)). `buf breaking` checks all of these but meaning with `FIELD_SAME_NAME`, `FIELD_SAME_JSON_NAME`, `FIELD_SAME_TYPE`, `FIELD_SAME_CARDINALITY`, `FIELD_SAME_ONEOF`, `FIELD_SAME_DEFAULT` and `ENUM_VALUE_SAME_NAME`, all in category `FILE`. `WIRE_JSON` lacks `FIELD_SAME_TYPE` and `FIELD_SAME_CARDINALITY`, so a project whose `buf breaking` uses `WIRE_JSON` (PB-PRE-1) must add both to `breaking.use` ([buf breaking rules](https://buf.build/docs/breaking/rules/), [`breaking.use`](https://buf.build/docs/configuration/v2/buf-yaml/) on 2026-11-01; checked with buf v1.73.0 `buf config ls-breaking-rules`) | P-4 | [lint] buf breaking (`FILE`, or `WIRE_JSON` with `FIELD_SAME_TYPE` and `FIELD_SAME_CARDINALITY`); [review] R-16c |
| PB-PRE-4 | Every enum must start with `<ENUM>_UNSPECIFIED = 0`, and its comment must say whether the set is frozen ([AIP-126](https://google.aip.dev/126)) | P-4 | [lint] buf `ENUM_ZERO_VALUE_SUFFIX`; [review] R-16d |
| PB-PRE-5 | A state that may gain values must be an enum, not a `bool` | P-4 | [review] R-16d |
| PB-PRE-6 | Errors must be returned as a status code plus a stable reason code from the contract's error registry, never as free text | P-4 | [review] R-5b, R-16e; [test] contract tests |
| PB-PRE-7 | Every RPC must have a documented deadline expectation and idempotency (safe to retry or not), stated in its leading comment | P-2 | [review] R-16f |
| PB-PRE-8 | A repeated field or `bytes` field that crosses a trust boundary must have a maximum size | P-2 | [lint] protovalidate rules |
| PB-PRE-9 | An error must carry a `google.rpc.ErrorInfo` detail whose `reason` comes from the error registry (UPPER_SNAKE_CASE, at most 63 characters) and whose `domain` names the service ([AIP-193](https://google.aip.dev/193)). Error metrics are labelled by this reason (OBS-8) | P-4 | [review] R-16e; [test] contract tests |
| PB-PRE-10 | Trace context and correlation identifiers travel in request metadata (OBS-11), never in message fields; a message must not declare a trace or span ID field. CI fails on a field the change adds or changes whose name is, or ends in `_` followed by, one of `trace_id`, `traceid`, `span_id`, `spanid`, `traceparent`, `trace_parent`, `tracestate`, `trace_state`, `trace_context`, `tracecontext`, `trace_flags`, `traceflags`, `baggage`, `correlation_id` or `correlationid` (field names are `snake_case`, PB-STY-1); a field that carries trace context or a correlation identifier under another name breaks the rule too. A field whose name matches but carries neither is a `guideline: PB-PRE-10` entry in `lint-suppressions.yaml` (common §6) | P-7 | [ci] field-name scan; [review] R-16g |
| PB-PRE-11 | Every gRPC or Connect server must implement `grpc.health.v1.Health` (OBS-14) | P-3 | [test] |
| PB-PRE-12 | DATA-1 in contracts: an RPC whose result can lead its caller to a destructive operation (it returns data that a caller, such as a syncer, reconciler or cleanup, may delete or overwrite on) must say so in its leading comment, and its response message must carry an enum field `result_status` whose values are `<ENUM>_UNSPECIFIED = 0`, `<ENUM>_COMPLETE`, `<ENUM>_EMPTY` and `<ENUM>_PARTIAL`, which the server sets on every reply. A failure is a non-OK status with its reason code (PB-PRE-6, PB-PRE-9), never an OK reply. A reply that holds one page of several, or that stopped at a limit, a deadline or an unavailable shard, is `_PARTIAL`, also when it holds no items. In a server stream every message except the last carries `_PARTIAL`, and only the last carries `_COMPLETE` or `_EMPTY`. A client must treat `_UNSPECIFIED`, an unset field, an unknown value, a stream that ends without a `_COMPLETE` or `_EMPTY` message and a stream that ends with a non-OK status as failed | P-13, P-4 | [review] R-16l, R-D1a, R-D1b; [test] contract tests |

## 4. Safety

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| PB-SAF-1 | Field bounds and formats must be [protovalidate](https://protovalidate.com/) annotations, not comments, and every server must run validation before using a request | P-9 | [lint] buf `PROTOVALIDATE`; [test] |
| PB-SAF-2 | Times and durations must be `google.protobuf.Timestamp` and `Duration`. CI fails on a field the change adds or changes, of a scalar or `string` type, whose name is `time`, `timestamp`, `duration`, `timeout` or `ttl`, or ends in `_time`, `_at`, `_ts`, `_timestamp`, `_duration`, `_timeout`, `_ttl`, `_ms`, `_us`, `_ns`, `_sec`, `_secs`, `_seconds`, `_millis`, `_micros` or `_nanos`; a time or duration under another name breaks the rule too. A field whose name matches but holds no time or duration is a `guideline: PB-SAF-2` entry in `lint-suppressions.yaml` (common §6) | P-9 | [ci] time-field scan; [review] R-16h |
| PB-SAF-3 | A secret must not be a field of a message that is logged, stored or returned to a client | P-1 | [review] R-16i |
| PB-SAF-4 | Serialised bytes must not be compared or hashed for identity; serialisation is not stable ([dos and don'ts](https://protobuf.dev/best-practices/dos-donts/)) | P-5 | [review] R-16j |

## 5. Style

| Id | Rule | Enforcer |
|---|---|---|
| PB-STY-1 | Files `lower_snake_case.proto`; messages, enums and services `TitleCase`; services end in `Service`; fields `snake_case`, repeated fields plural; enum values `UPPER_SNAKE_CASE` prefixed with the enum name | [lint] buf `STANDARD` |
| PB-STY-2 | Every message, field, enum, enum value, service and RPC must carry a leading comment that states its contract | [lint] buf `COMMENTS` |
| PB-STY-3 | Files should use `syntax = "proto3"`, unless the project profile records, with a link to each generator's documentation, that every generator pinned in `buf.gen.yaml` (PB-TOOL-2) supports the latest edition, and the file declares that edition ([editions](https://protobuf.dev/editions/overview/)) | [review] R-16k |
| PB-STY-4 | Layout is `buf format` output | [lint] `buf format -d` |

## 6. Testing

| Id | Rule | Enforcer |
|---|---|---|
| PB-TST-1 | Each generated language has a round-trip test (binary and JSON) over a shared fixture set | [ci] |
| PB-TST-2 | Each validation rule has a passing and a failing fixture | [test] |

## 7. Rule-to-enforcer map

| Rules | Check | Kind |
|---|---|---|
| PB-TOOL-1, PB-MOD-1, PB-MOD-2, PB-PRE-4, PB-STY-1, PB-STY-2, PB-STY-4 | buf lint (`STANDARD`, `COMMENTS`), buf format | lint |
| PB-PRE-1 to PB-PRE-3 | buf breaking | lint |
| PB-SAF-1, PB-PRE-8, PB-TST-2 | protovalidate rules, validation tests | lint, test |
| PB-TOOL-2, PB-TOOL-3, PB-MOD-4, PB-PRE-10, PB-SAF-2, PB-TST-1 | generator pin check, BSR module age check, hash check, field-name scan, time-field scan, round-trip tests | ci |
| PB-TOOL-3, PB-MOD-3, PB-PRE-2 to PB-PRE-7, PB-PRE-9 to PB-PRE-12, PB-SAF-2 to PB-SAF-4, PB-STY-3 | rubric questions R-5b, R-16a to R-16l, R-D1a, R-D1b, R-T5a to R-T5d; contract and health tests | review, test |
