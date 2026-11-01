# Protobuf coding guidelines

> Rules for `.proto` contracts and the gRPC and Connect services built on them. Read by every implementer and verifier session, human or agent, working on a contract, after the [common coding guidelines](common-coding-guidelines.md).

**Version:** 0.3.0 (2026-10-09). Bases: [protobuf.dev style guide](https://protobuf.dev/programming-guides/style/), [proto best practices](https://protobuf.dev/best-practices/dos-donts/), [AIP-180](https://google.aip.dev/180), [AIP-126](https://google.aip.dev/126).

A contract is the strongest seam in a system (P-7): every rule here keeps it stable and its meaning explicit.

## 1. Tools

| Id | Rule | Enforcer |
|---|---|---|
| PB-TOOL-1 | Contracts must be built, linted and checked for breaking changes with buf, pinned per project (v1.73.0 on 2026-10-09), baseline [`configs/protobuf/buf.yaml`](../configs/protobuf/buf.yaml) | [lint] `buf lint`, `buf breaking`, `buf format -d` |
| PB-TOOL-2 | Every code generator (protobuf-go, connect-go, protobuf-es, protobuf C++, gRPC) must be pinned in `buf.gen.yaml`. A consumer that links a protobuf runtime must pin the same version, because the C++ runtime needs an exact match with its generated code ([version support](https://protobuf.dev/support/version-support/)) | [ci] |

## 2. Modularity

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| PB-MOD-1 | One buf module per contract repository. Packages are `<org>.<area>.v<N>`; the directory path matches the package | P-6 | [lint] buf `PACKAGE_DIRECTORY_MATCH`, `PACKAGE_VERSION_SUFFIX` |
| PB-MOD-2 | Each RPC has its own request and response messages, named `<Rpc>Request` and `<Rpc>Response`; `google.protobuf.Empty` and shared request types must not be used | P-7 | [lint] buf `RPC_REQUEST_RESPONSE_UNIQUE`, `RPC_REQUEST_STANDARD_NAME`, `RPC_RESPONSE_STANDARD_NAME` |
| PB-MOD-3 | Wire messages and storage messages must be separate types | P-7 | [review] |
| PB-MOD-4 | A consumer that copies contract files must check them against the source by hash in CI | P-7 | [ci] |

## 3. Predictability

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| PB-PRE-1 | Contracts must pass `buf breaking` against the last released tag, with category `FILE` or, at minimum, `WIRE_JSON` ([buf breaking](https://buf.build/docs/breaking/rules/)) | P-7 | [lint] buf breaking |
| PB-PRE-2 | A field number or enum value must never be reused. A deleted field or value must have its number and name `reserved` in the same change | P-4 | [lint] buf breaking; [review] |
| PB-PRE-3 | Within a major version a field must not be renamed, retyped (even wire-compatibly), moved into or out of a `oneof`, or changed in default or meaning. Such a change needs a new `v<N+1>` package ([AIP-180](https://google.aip.dev/180)) | P-4 | [review] (`WIRE_JSON` does not catch renames) |
| PB-PRE-4 | Every enum must start with `<ENUM>_UNSPECIFIED = 0`, and its comment must say whether the set is frozen ([AIP-126](https://google.aip.dev/126)) | P-4 | [lint] buf `ENUM_ZERO_VALUE_SUFFIX`; [review] |
| PB-PRE-5 | A state that may gain values must be an enum, not a `bool` | P-4 | [review] |
| PB-PRE-6 | Errors must be returned as a status code plus a stable reason code from the contract's error registry, never as free text | P-4 | [review]; [test] contract tests |
| PB-PRE-7 | Every RPC must have a documented deadline expectation and idempotency (safe to retry or not) | P-2 | [review] |
| PB-PRE-8 | A repeated field or `bytes` field that crosses a trust boundary must have a maximum size | P-2 | [lint] protovalidate rules |
| PB-PRE-9 | An error must carry a `google.rpc.ErrorInfo` detail whose `reason` comes from the error registry (UPPER_SNAKE_CASE, at most 63 characters) and whose `domain` names the service ([AIP-193](https://google.aip.dev/193)). Error metrics are labelled by this reason (OBS-8) | P-4 | [review]; [test] contract tests |
| PB-PRE-10 | Trace context and correlation identifiers travel in request metadata (OBS-11), never in message fields; a message must not declare a trace or span ID field | P-7 | [review] |
| PB-PRE-11 | Every gRPC or Connect server must implement `grpc.health.v1.Health` (OBS-14) | P-3 | [test] |

## 4. Safety

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| PB-SAF-1 | Field bounds and formats must be [protovalidate](https://protovalidate.com/) annotations, not comments, and every server must run validation before using a request | P-9 | [lint] buf `PROTOVALIDATE`; [test] |
| PB-SAF-2 | Times and durations must be `google.protobuf.Timestamp` and `Duration` | P-9 | [review] |
| PB-SAF-3 | A secret must not be a field of a message that is logged, stored or returned to a client | P-1 | [review] |
| PB-SAF-4 | Serialised bytes must not be compared or hashed for identity; serialisation is not stable ([dos and don'ts](https://protobuf.dev/best-practices/dos-donts/)) | P-5 | [review] |

## 5. Style

| Id | Rule | Enforcer |
|---|---|---|
| PB-STY-1 | Files `lower_snake_case.proto`; messages, enums and services `TitleCase`; services end in `Service`; fields `snake_case`, repeated fields plural; enum values `UPPER_SNAKE_CASE` prefixed with the enum name | [lint] buf `STANDARD` |
| PB-STY-2 | Every message, field, enum, enum value, service and RPC must carry a leading comment that states its contract | [lint] buf `COMMENTS` |
| PB-STY-3 | Files should use `syntax = "proto3"` until every pinned generator is confirmed for the latest edition ([editions](https://protobuf.dev/editions/overview/)) | [review] |
| PB-STY-4 | Layout is `buf format` output | [lint] |

## 6. Testing

| Id | Rule | Enforcer |
|---|---|---|
| PB-TST-1 | Each generated language has a round-trip test (binary and JSON) over a shared fixture set | [ci] |
| PB-TST-2 | Each validation rule has a passing and a failing fixture | [test] |

## 7. Rule-to-enforcer map

| Rules | Check | Kind |
|---|---|---|
| PB-TOOL-1, PB-MOD-1, PB-MOD-2, PB-PRE-4, PB-STY-1, PB-STY-2, PB-STY-4 | buf lint (`STANDARD`, `COMMENTS`), buf format | lint |
| PB-PRE-1, PB-PRE-2 | buf breaking | lint |
| PB-SAF-1, PB-PRE-8, PB-TST-2 | protovalidate rules, validation tests | lint, test |
| PB-TOOL-2, PB-MOD-4, PB-TST-1 | generator pin check, hash check, round-trip tests | ci |
| PB-MOD-3, PB-STY-3, PB-PRE-3, PB-PRE-5 to PB-PRE-7, PB-PRE-9 to PB-PRE-11, PB-SAF-2 to PB-SAF-4 | rubric, contract and health tests | review, test |
