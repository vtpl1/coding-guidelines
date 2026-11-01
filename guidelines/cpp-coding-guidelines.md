# C++ coding guidelines

> Rules for C++20 code. Read by every implementer and verifier session, human or agent, working on C++ code, after the [common coding guidelines](common-coding-guidelines.md).

**Version:** 0.3.0 (2026-10-09). Base: [C++ Core Guidelines](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines). A project may restrict where C++ is used (for example to wrappers around vendor SDKs) in its profile.

## 1. Tools

| Id | Rule | Enforcer |
|---|---|---|
| CPP-TOOL-1 | Standard C++20 with compiler extensions off; CMake with presets; dependencies through vcpkg in manifest mode with a pinned `builtin-baseline` ([vcpkg.json](https://learn.microsoft.com/en-us/vcpkg/reference/vcpkg-json)) | [ci] build preset |
| CPP-TOOL-2 | clang-format and clang-tidy from one LLVM release, pinned per project (22.1.8 on 2026-10-09; 23.1.3 is the latest), baselines in [`configs/cpp/`](../configs/cpp/). Third-party headers are system headers and are not analysed | [lint] |
| CPP-TOOL-3 | Warnings: GCC/Clang `-Wall -Wextra -Wpedantic -Wconversion -Wshadow -Wformat=2 -Wimplicit-fallthrough -Werror`; MSVC `/W4 /WX /permissive-` | [ci] |
| CPP-TOOL-4 | A dependency should set `"default-features": false`; a dependency that must match generated code (protobuf, gRPC) must be pinned with `overrides` | [ci] |

## 2. Modularity

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| CPP-MOD-1 | Each library is a CMake target with `PUBLIC` headers in `include/<project>/<lib>/` and everything else `PRIVATE`; targets link by name, never by include path | P-7 | [review] |
| CPP-MOD-2 | Code lives in a project namespace; `using namespace` must not appear in a header | P-7 | [lint] `google-build-using-namespace` |
| CPP-MOD-3 | A third-party or C API must be wrapped in a small RAII class or `std::unique_ptr` with a custom deleter on first acquisition; its types must not leak into the module's public header | P-1, P-7 | [review] |
| CPP-MOD-4 | Headers must be self-contained with `#pragma once` and include what they use | P-7 | [lint] `misc-include-cleaner` |

## 3. Predictability

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| CPP-PRE-1 | Every resource (memory, file, socket, GPU stream, SDK handle) must be owned by an RAII object (Core Guidelines R.1) | P-1 | [lint] `cppcoreguidelines-owning-memory`, `cppcoreguidelines-no-malloc` |
| CPP-PRE-2 | No raw `new` or `delete`. Owning pointers are `std::unique_ptr` by default and `std::shared_ptr` only for real shared ownership; a raw pointer or reference never owns (R.3, R.11, I.11) | P-1 | [lint] `cppcoreguidelines-owning-memory`, `modernize-make-unique` |
| CPP-PRE-3 | Rule of zero, or all five special members (C.20, C.21) | P-1 | [lint] `cppcoreguidelines-special-member-functions` |
| CPP-PRE-4 | Internal code must return a status type (`absl::Status`/`StatusOr`, or `std::expected` once the project builds as C++23 — it is C++23, not C++20, [cppreference](https://en.cppreference.com/w/cpp/utility/expected)). A returned status must not be discarded | P-4 | [lint] `bugprone-unused-return-value`, `modernize-use-nodiscard` |
| CPP-PRE-5 | No exception may cross a module boundary, an RPC handler or a C callback. Each such entry point catches at its top and returns a status with a reason code | P-4 | [lint] `bugprone-exception-escape`; [test] |
| CPP-PRE-6 | Every thread must be a `std::jthread` (or owned by a pool) stopped through `std::stop_token`; detached threads must not be used | P-3 | [review] |
| CPP-PRE-7 | Shared state is guarded by one mutex per invariant with `std::scoped_lock`; atomics only for counters and flags | P-3 | [review]; [ci] TSan |
| CPP-PRE-8 | A `switch` on an enum is exhaustive with no `default` | P-4 | [lint] `hicpp-multiway-paths-covered`, `-Wswitch-enum` |
| CPP-PRE-9 | Library and plugin code must not write to `stdout` or `stderr` or choose a logging backend. It logs and counts through an interface its host passes in, so the host adds trace context and applies the telemetry schema (OBS-2, OBS-4) | P-8 | [review] |
| CPP-PRE-10 | A path that runs per frame, packet or sample must not log. It increments counters the host exports and logs a state change once (OBS-18) | P-2 | [review] |

## 4. Safety

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| CPP-SAF-1 | A buffer crosses a function as `std::span`, never as pointer plus length (I.13) | P-2 | [lint] `cppcoreguidelines-pro-bounds-*` |
| CPP-SAF-2 | A view (`std::span`, `std::string_view`, iterator, reference) must not outlive its owner, must not be stored in a member, and must not be returned to a temporary | P-1 | [review]; [ci] ASan |
| CPP-SAF-3 | Element access must be bounds-checked in every build through library hardening: `-D_GLIBCXX_ASSERTIONS` for libstdc++, `_LIBCPP_HARDENING_MODE_FAST` for libc++ ([libc++ hardening](https://libcxx.llvm.org/Hardening.html)); `.at()` where a failure is a handled error | P-2 | [ci] preset |
| CPP-SAF-4 | Release builds must use the [OpenSSF hardening base set](https://best.openssf.org/Compiler-Hardening-Guides/Compiler-Options-Hardening-Guide-for-C-and-C++.html): `-D_FORTIFY_SOURCE=3 -fstack-protector-strong -fstack-clash-protection -fcf-protection=full` (x86_64) `-fPIE -pie -Wl,-z,relro,-z,now,-z,noexecstack` and should add `-ftrivial-auto-var-init=zero` | P-9 | [ci] release preset |
| CPP-SAF-5 | MSVC builds must use `/sdl` and `/guard:cf` ([MSVC `/sdl`](https://learn.microsoft.com/en-us/cpp/build/reference/sdl-enable-additional-security-checks)) | P-9 | [ci] preset |
| CPP-SAF-6 | Tests run under ASan with UBSan in one build and TSan in another, with zero findings | P-1 | [ci] |
| CPP-SAF-7 | No C-style casts, `reinterpret_cast` only in a wrapper with an invariant comment, no `union` type punning (use `std::bit_cast`) | P-9 | [lint] `cppcoreguidelines-pro-type-*` |
| CPP-SAF-8 | Every parser of external input has a libFuzzer target | P-9 | [ci] |

## 5. Style

| Id | Rule | Enforcer |
|---|---|---|
| CPP-STY-1 | Types and functions `CamelCase`, variables `lower_case`, members `lower_case_`, constants `kCamelCase` | [lint] `readability-identifier-naming` |
| CPP-STY-2 | Layout is `clang-format` output | [lint] `clang-format --dry-run --Werror` |
| CPP-STY-3 | `const` by default; `[[nodiscard]]` on functions whose result must be used; `enum class` only | [lint] `misc-const-correctness`, `modernize-use-nodiscard`, `cppcoreguidelines-use-enum-class` |

## 6. Testing

| Id | Rule | Enforcer |
|---|---|---|
| CPP-TST-1 | Unit tests with GoogleTest, one test binary per library target | [ci] |
| CPP-TST-2 | Tests must not sleep; synchronise on futures, latches or an injected clock | [review] |

## 7. Rule-to-enforcer map

| Rules | Check | Kind |
|---|---|---|
| CPP-MOD-2, CPP-MOD-4, CPP-PRE-1 to CPP-PRE-5, CPP-PRE-8, CPP-SAF-1, CPP-SAF-7, CPP-STY-* | clang-tidy, clang-format | lint |
| CPP-TOOL-*, CPP-SAF-3 to CPP-SAF-6, CPP-SAF-8, CPP-TST-1 | CMake presets, sanitizer and fuzz jobs | ci |
| CPP-MOD-1, CPP-MOD-3, CPP-PRE-6, CPP-PRE-7, CPP-PRE-9, CPP-PRE-10, CPP-SAF-2, CPP-TST-2 | rubric, TSan, ASan | review, ci |
