# Go coding guidelines

> Rules for Go code: package and module design, multi-module repositories, errors, concurrency, memory safety, performance and testing. Read by every implementer and verifier session, human or agent, working on Go code, after the [common coding guidelines](common-coding-guidelines.md).

**Version:** 0.3.0 (2026-10-09), written against Go 1.27. Bases: [Go memory model](https://go.dev/ref/mem), [Go Code Review Comments](https://go.dev/wiki/CodeReviewComments), [module layout](https://go.dev/doc/modules/layout), [go.mod reference](https://go.dev/ref/mod). [Effective Go](https://go.dev/doc/effective_go) is background only: it is not updated for generics, modules or iterators. The [Google Go Style Guide](https://google.github.io/styleguide/go/) is a secondary reference. Go adds a performance section (§5) to the common section order.

## 1. Tools

| Id | Rule | Enforcer |
|---|---|---|
| GO-TOOL-1 | The toolchain must be the newest patch of a supported Go release (each release is supported until two newer ones exist, [release policy](https://go.dev/doc/devel/release#policy); 1.27.2 on 2026-10-09). Builds run with `GOTOOLCHAIN=local` | [ci] |
| GO-TOOL-2 | golangci-lint is pinned per project (v2.14.0 on 2026-10-09; supports Go 1.27 and bundles staticcheck 2026.2.1 / v0.8.1 and gofumpt 0.12.0, [changelog](https://github.com/golangci/golangci-lint/blob/main/CHANGELOG.md)), baseline [`configs/go/.golangci.yml`](../configs/go/.golangci.yml) | [lint] |
| GO-TOOL-3 | `go vet`, `govulncheck` (reachable code clean) and `go test -race` run on every supported platform | [ci] |
| GO-TOOL-4 | Code must have no pending modernizer fix for its `go` version ([Go 1.26 `go fix`](https://go.dev/doc/go1.26#tools), [Go 1.27 modernizers](https://go.dev/doc/go1.27#go-fix)) | [lint] golangci `modernize`; [ci] `go fix -diff ./...` |
| GO-TOOL-5 | Build and code-generation tools must be pinned with the `tool` directive in `go.mod` and run with `go tool <name>` (Go 1.24, [go.mod `tool`](https://go.dev/ref/mod#go-mod-file-tool)); no `tools.go` file | [review] |

## 2. Modularity

### 2.1 Packages

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| GO-MOD-1 | A package is named for what it provides: singular, lower case, no underscores. `util`, `common`, `misc`, `helpers`, `manager`, `api`, `types` and `interfaces` must not be package names ([CodeReviewComments](https://go.dev/wiki/CodeReviewComments#package-names)) | P-6 | [lint] revive `var-naming`; [review] |
| GO-MOD-2 | Layout per module: `cmd/<binary>/main.go` for wiring only (parse configuration, build the object graph, run, exit); `internal/<capability>/` for everything else; a public package only where another module is meant to import it ([layout](https://go.dev/doc/modules/layout)). Generated code lives under `gen/` and is never edited | P-7 | [review] |
| GO-MOD-3 | `main` is the only place that creates the root `context`, installs signal handling (`signal.NotifyContext`), reads the environment and calls `os.Exit` | P-8 | [lint] forbidigo, revive `deep-exit` |
| GO-MOD-4 | Allowed imports per module are listed in a boundaries file and checked in CI. A module that guards a sensitive seam imports only the standard library, pinned libraries and generated contract types | P-7 | [lint] depguard; [ci] import check |

### 2.2 API design

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| GO-MOD-5 | Accept interfaces, return concrete types. The consumer declares the small interface it needs, in its own package ([CodeReviewComments](https://go.dev/wiki/CodeReviewComments#interfaces)) | P-7 | [lint] ireturn |
| GO-MOD-6 | The zero value of an exported type is useful, or impossible to obtain (unexported fields plus a validating `New…` constructor) | P-4 | [review] |
| GO-MOD-7 | Exported identifiers carry a doc comment that states the contract: purpose, preconditions, errors returned, concurrency safety, zero value | P-7 | [lint] revive `exported`; [review] |
| GO-MOD-8 | Option structs, not long parameter lists; at most three results | P-7 | [lint] revive `argument-limit`, `function-result-limit` |
| GO-MOD-9 | An exported API changes by addition only within a major version: a method is never added to an exported interface that others implement (an interface meant to grow carries an unexported method), and a replaced identifier carries a `Deprecated:` paragraph and should carry `//go:fix inline` ([module compatibility](https://go.dev/blog/module-compatibility), [inliner](https://go.dev/blog/inliner)) | P-7 | [lint] staticcheck `SA1019`; [review] |
| GO-MOD-10 | Use a type parameter (including a Go 1.27 generic method) only when the same code repeats across types; use an interface when behaviour differs ([when to use generics](https://go.dev/blog/when-generics)). Generic methods do not satisfy interface methods | P-6 | [review] |
| GO-MOD-11 | A container that exposes its elements does so with `All() iter.Seq…` (and `Keys`, `Values`, `Backward` where they apply); an iterator stops when `yield` returns false; a pull iterator's `stop` is always called ([range functions](https://go.dev/blog/range-functions)) | P-1 | [review] |
| GO-MOD-12 | Protobuf messages are read through generated getters | P-4 | [lint] protogetter |

### 2.3 Modules, repositories and workspaces

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| GO-MOD-13 | A repository should be one module. A separate module is created only for a part that ships or versions on its own, has a much smaller dependency set, or is a replaceable seam ([Modules FAQ](https://go.dev/wiki/Modules#faqs--multi-module-repositories)) | P-6 | [review] |
| GO-MOD-14 | A module in a subdirectory is released with a prefix tag `<subdir>/vX.Y.Z` ([managing source](https://go.dev/doc/modules/managing-source)). From v2 the module path ends in `/vN` | P-7 | [ci] release check |
| GO-MOD-15 | A module consumed from another repository is required at a tagged semantic version on the default branch, never a pseudo-version | P-7 | [ci] `go.mod` scan |
| GO-MOD-16 | `go.work` should not be committed ("generally inadvisable", [workspaces](https://go.dev/ref/mod#workspaces)). It may be committed only in a repository whose modules always release together; CI must then also build, vet and test every module with `GOWORK=off` | P-7 | [ci] |
| GO-MOD-17 | Modules built together require the same version of each shared module | P-5 | [ci] `go.mod` scan |
| GO-MOD-18 | A committed `go.mod` has no `replace` to a local path (use an uncommitted `go.work`) and no `retract` without a reason | P-7 | [lint] gomoddirectives |
| GO-MOD-19 | The `go` line is within the supported releases. A library module consumed by others should declare the oldest supported line; a service may declare the newest ([toolchains](https://go.dev/doc/toolchain)) | P-5 | [lint] gomoddirectives `go-version-pattern` |
| GO-MOD-20 | `go.sum` is committed; CI runs `go mod verify`, builds with `-mod=readonly`, and `go mod tidy -diff` must be empty | P-5 | [ci] |
| GO-MOD-21 | Standard library first, including `uuid` (Go 1.27) and `encoding/json/v2`. A new third-party module passes the project's licence and intake check | P-7 | [lint] depguard; [ci] |
| GO-MOD-22 | Denied imports: `log` (use `log/slog`), `io/ioutil`, `github.com/pkg/errors`, weak crypto packages (`crypto/md5`, `crypto/sha1`, `crypto/des`, `crypto/rc4` outside non-security use), `go.uber.org/automaxprocs` | P-7 | [lint] depguard |

## 3. Predictability

### 3.1 Errors

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| GO-PRE-1 | Every error is checked; `_ = err` and unchecked type assertions are findings. `err` is checked before any other result of the call is used ([Go 1.25 nil-check fix](https://go.dev/doc/go1.25#compiler)) | P-4 | [lint] errcheck (`check-blank`, `check-type-assertions`), forcetypeassert |
| GO-PRE-2 | Wrap with `%w` and context that names the operation and the identifier, not the cause again: `fmt.Errorf("open segment %s: %w", id, err)`. Errors from another package are wrapped before return | P-4 | [lint] errorlint, wrapcheck |
| GO-PRE-3 | Classify with sentinel errors (`var ErrExpired = errors.New("expired")`) and typed errors, checked with `errors.Is` and `errors.AsType[E]` (Go 1.26); never compare error strings; never an unnamed `errors.New` at the return site | P-4 | [lint] err113, errname, errorlint, modernize `errorsastype` |
| GO-PRE-4 | `nil, nil` and swallowing an error into `nil` are findings | P-4 | [lint] nilnil, nilerr |
| GO-PRE-5 | Library code does not call `panic`, `log.Fatal` or `os.Exit`. A goroutine that runs foreign or parser code recovers at its top, converts the panic to a typed error with a reason code, and reports it to its owner. `errgroup` does not recover panics ([errgroup](https://pkg.go.dev/golang.org/x/sync/errgroup)) | P-4 | [lint] forbidigo, revive `deep-exit`; [test] fuzzing |
| GO-PRE-6 | SEC-10 and PB-PRE-9 are applied in one place per server: an interceptor maps typed errors with `errors.Is`/`errors.AsType` to `connect.NewError` or `status.Error` with an `ErrorInfo` detail; handlers never build client errors | P-4 | [review]; [test] |

### 3.2 Concurrency and goroutine lifetime

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| GO-PRE-7 | Every goroutine has an owner, a stop condition and a join ([goroutine lifetimes](https://go.dev/wiki/CodeReviewComments#goroutine-lifetimes)). Start it from `errgroup.Group` when tasks return errors (with `SetLimit` for bounded fan-out), or `sync.WaitGroup.Go` (Go 1.25) for tasks that cannot fail or panic. No fire-and-forget `go f()` | P-3 | [lint] modernize `waitgroupgo`, govet `waitgroup`; [review]; [test] GO-TST-4 |
| GO-PRE-8 | Prefer synchronous functions; let the caller add concurrency | P-3 | [review] |
| GO-PRE-9 | `ctx context.Context` is the first parameter of every function that does I/O, blocks or calls another service. It is never stored in a struct; library code never calls `context.Background()` or `context.TODO()` | P-3 | [lint] revive `context-as-argument`, containedctx, contextcheck, noctx, forbidigo |
| GO-PRE-10 | Channels are bounded and have a stated policy when full: block with `ctx.Done()`, drop oldest, or drop newest with a counter. Unbounded queues and unbounded `append` to shared buffers are defects | P-2 | [review] |
| GO-PRE-11 | Only the sending owner closes a channel; a receiver never closes it (`go doc builtin.close`) | P-1 | [review] |
| GO-PRE-12 | Code must not rely on `select` order among ready cases; the choice is uniform pseudo-random ([spec](https://go.dev/ref/spec#Select_statements)). Priority needs a separate non-blocking check first | P-5 | [review] |
| GO-PRE-13 | Never `time.Sleep`: wait on a `time.Timer` or channel in a `select` with `ctx.Done()`. Timers follow Go 1.23 semantics (unbuffered channels, no drain after `Stop`, no `len(t.C)` polling, [Go 1.23](https://go.dev/doc/go1.23#timer-changes)). Time comes from an injected clock | P-5 | [lint] forbidigo |
| GO-PRE-14 | Shared state is guarded by one mutex per invariant or owned by one goroutine; atomics (typed: `atomic.Int64`, `atomic.Pointer[T]`) only for counters and flags. `sync` values are not copied. Loop variables are per-iteration since Go 1.22; no `x := x` copies | P-1 | [lint] govet `copylocks`, revive `atomic`, modernize `atomictypes`, `forvar`, copyloopvar |
| GO-PRE-15 | Code must not set `GOMAXPROCS` at run time; Linux defaults follow the cgroup CPU limit since Go 1.25 ([container-aware GOMAXPROCS](https://go.dev/blog/container-aware-gomaxprocs)) | P-5 | [lint] forbidigo `runtime.GOMAXPROCS` |
| GO-PRE-16 | Goroutine labels (`pprof.Do`, `SetGoroutineLabels`) must not carry data that logs may not carry; Go 1.27 prints them in tracebacks ([Go 1.27](https://go.dev/doc/go1.27#runtime)) | P-1 | [review] |

### 3.3 Logging, metrics and tracing

Implements the [observability coding guidelines](observability-coding-guidelines.md) with `log/slog` and OpenTelemetry.

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| GO-PRE-17 | One `*slog.Logger` is injected into each component; no package-level logger and no `fmt.Print*` or `log.*` | P-8 | [lint] sloglint `no-global`, forbidigo, depguard `log` |
| GO-PRE-18 | Structured attributes only, static lower-case messages, keys from the project's log schema, and the `…Context` methods wherever a context is in scope | P-5 | [lint] sloglint `attr-only`, `static-msg`, `msg-style`, `context: scope` |
| GO-PRE-19 | A type that holds personal data, credentials or secrets implements `slog.LogValuer` (and `String`) to redact itself | P-1 | [review]; [test] log scan |
| GO-PRE-20 | OpenTelemetry spans are ended on every path and record errors | P-1 | [lint] spancheck |
| GO-PRE-26 | Tracer and meter providers are passed in as constructor parameters or options (OBS-2). Only `main` calls `otel.SetTracerProvider`, `otel.SetMeterProvider` and `otel.SetTextMapPropagator`, and the propagator is `propagation.NewCompositeTextMapPropagator(propagation.TraceContext{}, propagation.Baggage{})` (OBS-11) | P-8 | [lint] forbidigo |
| GO-PRE-27 | Trace context is extracted and injected by the transport, not by handlers: `otelhttp.NewHandler` and `otelhttp.NewTransport` for HTTP, the `otelconnect` interceptor for Connect, `otelgrpc.NewServerHandler` and `otelgrpc.NewClientHandler` stats handlers for gRPC (OBS-11, OBS-13). Span names are route templates or RPC methods | P-7 | [review]; [test] |
| GO-PRE-28 | The root `slog.Handler` adds the trace ID and span ID from the record's context (the `otelslog` bridge, or a wrapping handler that reads `trace.SpanContextFromContext`), so every `…Context` call of GO-PRE-18 is correlated (OBS-7) | P-5 | [test] |
| GO-PRE-29 | `net/http/pprof` and `expvar` are imported only by `main`; both register handlers on `http.DefaultServeMux` when imported. `http.DefaultServeMux` is never served: debug handlers go on their own `http.ServeMux` on a loopback or authenticated listener (OBS-16) | P-9 | [lint] depguard, gosec `G108` |
| GO-PRE-30 | Runtime metrics (goroutine count `/sched/goroutines:goroutines`, heap, GC pauses) are exported from [`runtime/metrics`](https://pkg.go.dev/runtime/metrics). OBS-9 covers every channel and pool of GO-PRE-10 and every `errgroup` scope | P-2 | [review] |

### 3.4 I/O, resources and configuration

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| GO-PRE-21 | Write in batches through `bufio.Writer` or an assembled buffer. Durability points (`Flush`, `File.Sync`, directory sync on Linux after create or rename) are stated in the design and placed only there | P-5 | [review]; [test] power-cut tests where durability matters |
| GO-PRE-22 | `Close` errors on a written file are checked and returned; a deferred `Close` on a writer is wrapped so its error is not lost | P-4 | [lint] errcheck |
| GO-PRE-23 | SQL rows and statements are closed and `rows.Err()` checked; HTTP bodies are closed | P-1 | [lint] sqlclosecheck, rowserrcheck, bodyclose |
| GO-PRE-24 | Configuration is read once in `main` into a typed struct, validated at start (fail with a reason code, never at first use), and passed down. Packages never call `os.Getenv` | P-8 | [lint] forbidigo |
| GO-PRE-25 | Closed sets are named types with constants; every `switch` on one is exhaustive | P-4 | [lint] exhaustive |

## 4. Safety

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| GO-SAF-1 | Go is memory-safe only without data races: a race on an interface, map, slice or string "can lead to arbitrary memory corruption" ([memory model](https://go.dev/ref/mem)). Every package's tests pass under `-race` (which also enables `checkptr`) on every supported platform | P-1 | [ci] `go test -race` |
| GO-SAF-2 | `unsafe` and cgo are allowed only in packages listed in the boundaries file with a recorded reason. Each such package has a test, runs under `-race` and, on Linux, an `-asan` build, and carries an invariant comment on every unsafe operation. Services build with `CGO_ENABLED=0` otherwise | P-1, P-7 | [lint] depguard `unsafe`; [ci] allow-list check |
| GO-SAF-3 | Each `unsafe.Pointer` conversion matches one of the six documented patterns ([`unsafe.Pointer`](https://pkg.go.dev/unsafe#Pointer)); pointer arithmetic uses `unsafe.Add`, `unsafe.Slice`, `unsafe.String`, `unsafe.SliceData` | P-1 | [lint] govet `unsafeptr`, modernize `unsafefuncs` |
| GO-SAF-4 | cgo code pins with `runtime.Pinner` any Go memory C keeps after the call ([cgo pointer rules](https://pkg.go.dev/cmd/cgo#hdr-Passing_pointers)) | P-1 | [lint] govet `cgocall`; [review] |
| GO-SAF-5 | A slice passed to another owner is read-only to the receiver unless its type says otherwise. A sub-slice that will be appended to is clipped (`slices.Clip`) so it cannot overwrite the parent's array | P-1 | [review] |
| GO-SAF-6 | A buffer returned to a `sync.Pool` is reset and never touched again by the returner; pool items may vanish at any time ([`sync.Pool`](https://pkg.go.dev/sync#Pool)) | P-1 | [review]; [test] |
| GO-SAF-7 | Non-memory resources are released by `Close`, never by finalizers. `runtime.SetFinalizer` must not be used; `runtime.AddCleanup` may be used only as a fallback to `Close` in an allow-listed package ([GC guide](https://go.dev/doc/gc-guide#Finalizers_cleanups_and_weak_pointers)). A `weak.Pointer` value is checked for nil on every use | P-1 | [lint] forbidigo |
| GO-SAF-8 | Memory limits are configuration, not code: `GOMEMLIMIT` and `GOGC` are set by the deployment, with 5–10 % headroom below the hard limit ([GC guide](https://go.dev/doc/gc-guide#Memory_limit)). Code never calls `debug.SetMemoryLimit`, `debug.SetGCPercent` or `runtime.GC` | P-2 | [lint] forbidigo |
| GO-SAF-9 | Readers bound every length field read from disk or the network before allocating; integer conversions are checked | P-2 | [lint] gosec `G115`; [test] fuzzing |
| GO-SAF-10 | Access to files below a configured directory goes through `os.Root` | P-9 | [lint] gosec `G304`; [review] |
| GO-SAF-11 | New JSON decoding of external input should use `encoding/json/v2`, whose defaults are stricter than v1 ([Go 1.27](https://go.dev/doc/go1.27#encoding_json_v2)) | P-9 | [review] |

## 5. Performance (hot packages)

A project tags the packages that run per item on a throughput-critical path (per frame, per packet, per request at high rate) as **hot** in its boundaries file. The rules here apply to hot packages; elsewhere clarity wins.

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| GO-PERF-1 | No allocation per item in steady state. Buffers come from a `sync.Pool` or a fixed ring sized at start. Each exported per-item function has a benchmark using `for b.Loop()` and `b.ReportAllocs()`, with allocs/op asserted in a budget | P-2 | [test] benchmark gate; [lint] prealloc, perfsprint, gocritic `performance` |
| GO-PERF-2 | Non-test files of hot packages must not import `fmt`, `reflect`, `encoding/json`, `encoding/json/v2` or `encoding/json/jsontext` | P-2 | [lint] depguard hot profile |
| GO-PERF-3 | No `interface{}` boxing, no `defer` in tight per-item loops, no maps keyed by strings built per item. Calls between hot packages use concrete types | P-2 | [lint] gocritic `hugeParam`, `rangeValCopy`; [review] |
| GO-PERF-4 | A buffer shared across holders is a reference-counted handle with `Retain`/`Release`; a holder that keeps it past the call retains it, and the owning type carries an invariant comment | P-1 | [review]; [test] use-after-release build tag |
| GO-PERF-5 | Back-pressure is explicit: each hop has a bounded queue with a stated drop policy; a slow consumer never slows the producer of a critical path | P-2 | [test] slow-consumer tests |
| GO-PERF-6 | Service binaries on a hot path should be built with a committed `default.pgo` profile (`-pgo=auto`) from a representative run | P-5 | [ci] |

## 6. Style

| Id | Rule | Enforcer |
|---|---|---|
| GO-STY-1 | Layout is gofumpt plus goimports output; lines at most 120 characters | [lint] gofumpt, goimports, lll |
| GO-STY-2 | Use current idioms for the module's `go` version: `any`, `min`/`max`, `range` over int, `slices`/`maps` helpers, `strings.Cut`, `new(expr)` (Go 1.26) | [lint] modernize |
| GO-STY-3 | Receiver names are one or two letters, consistent across methods; no `this` or `self` | [lint] revive `receiver-naming` |
| GO-STY-4 | Initialisms keep one case: `ID`, `URL`, `HTTP` | [lint] revive `var-naming` |

## 7. Testing

| Id | Rule | Enforcer |
|---|---|---|
| GO-TST-1 | Table tests with a `name` field per case and `t.Run(tc.name, …)`; the name is a sentence about behaviour. Top-level names are `Test<Unit>_<Behaviour>` | [review] |
| GO-TST-2 | Helpers call `t.Helper()` first; temporary paths, environment and contexts come from `t.TempDir`, `t.Setenv` and `t.Context` | [lint] thelper, usetesting, tparallel |
| GO-TST-3 | No sleeping tests: synchronise on channels, an injected clock or `testing/synctest` | [lint] forbidigo `time.Sleep` |
| GO-TST-4 | Concurrent units are tested inside `synctest.Test`, which uses a fake clock, joins every goroutine in the bubble and fails on deadlock (`go doc testing/synctest`). Code that blocks on real I/O uses a goroutine-leak check instead. Soak runs record the `goroutineleak` profile (Go 1.27) | [test] |
| GO-TST-5 | Golden files under `testdata/` only for outputs a specification fixes byte for byte, regenerated with an `-update` flag and reviewed as a specification change | [review] |
| GO-TST-6 | Every parser and protocol decoder has a native fuzz target (`FuzzXxx`) with a seed corpus in `testdata/fuzz/`; a crash becomes a regression seed | [ci] |
| GO-TST-7 | Examples are `Example…` functions that compile and run, never code in comments | [ci] `go test` |
| GO-TST-8 | Network code under `synctest` uses `httptest.NewTestServer`; deterministic crypto tests use `testing/cryptotest.SetGlobalRandom` | [review] |

## 8. Rule-to-enforcer map

| Rules | Check | Kind |
|---|---|---|
| GO-STY-*, GO-TOOL-2, GO-TOOL-4 | gofumpt, goimports, lll, revive, modernize, `go fix -diff` | lint, ci |
| GO-MOD-1, GO-MOD-3 to GO-MOD-5, GO-MOD-7, GO-MOD-8, GO-MOD-12, GO-MOD-18, GO-MOD-19, GO-MOD-21, GO-MOD-22 | revive, forbidigo, depguard, ireturn, protogetter, gomoddirectives | lint |
| GO-MOD-14 to GO-MOD-17, GO-MOD-20 | `go.mod` scan, `GOWORK=off` run, `go mod verify`, `go mod tidy -diff` | ci |
| GO-PRE-1 to GO-PRE-5 | errcheck, errorlint, wrapcheck, err113, errname, nilnil, nilerr, forbidigo | lint |
| GO-PRE-7, GO-PRE-9, GO-PRE-13 to GO-PRE-15 | govet, contextcheck, containedctx, noctx, forbidigo, modernize | lint |
| GO-PRE-17, GO-PRE-18, GO-PRE-20, GO-PRE-26, GO-PRE-29 | sloglint, spancheck, forbidigo, depguard, gosec | lint |
| GO-PRE-22, GO-PRE-23, GO-PRE-24, GO-PRE-25 | errcheck, bodyclose, sqlclosecheck, rowserrcheck, forbidigo, exhaustive | lint |
| GO-SAF-1, GO-SAF-2 | `go test -race`, `-asan`, allow-list check | ci |
| GO-TOOL-1, GO-TOOL-3 | `GOTOOLCHAIN=local` build, toolchain version check, `go vet`, `govulncheck`, `go test -race` per platform | ci |
| GO-SAF-3, GO-SAF-4, GO-SAF-7 to GO-SAF-10 | govet, modernize, forbidigo, gosec | lint |
| GO-PERF-1, GO-PERF-2 | benchmarks with allocs budget, depguard hot profile | test, lint |
| GO-TST-2, GO-TST-3, GO-TST-6, GO-TST-7 | thelper, usetesting, forbidigo, fuzz presence check | lint, ci |
| GO-MOD-2, GO-MOD-6, GO-MOD-9 to GO-MOD-11, GO-MOD-13, GO-PRE-6, GO-PRE-8, GO-PRE-10 to GO-PRE-12, GO-PRE-16, GO-PRE-19, GO-PRE-21, GO-PRE-27, GO-PRE-28, GO-PRE-30, GO-TOOL-5, GO-SAF-5, GO-SAF-6, GO-SAF-11, GO-PERF-3 to GO-PERF-6, GO-TST-1, GO-TST-4, GO-TST-5, GO-TST-8 | rubric and tests | review, test |
