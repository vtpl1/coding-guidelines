# Python coding guidelines

> Rules for Python code: tooling, CI, test harnesses and scripts. Read by every implementer and verifier session, human or agent, working on Python code, after the [common coding guidelines](common-coding-guidelines.md).

**Version:** 0.3.0 (2026-10-09). A project that forbids interpreters in shipped artefacts says so in its profile; these rules then apply to its tooling only.

## 1. Tools

| Id | Rule | Enforcer |
|---|---|---|
| PY-TOOL-1 | Code must run on CPython 3.12 or later. CI must test the oldest and the newest supported line (3.12 and 3.14 on 2026-10-09; 3.11 is security-only until 2027-10, [devguide](https://devguide.python.org/versions/)) | [ci] Linux and Windows matrix |
| PY-TOOL-2 | Lint and format with ruff 0.16.10 ([releases](https://github.com/astral-sh/ruff/releases)), baseline [`configs/python/ruff.toml`](../configs/python/ruff.toml) | [lint] `ruff check --ignore-noqa` (ruff has no setting that disables `# noqa`, so CI passes the flag to enforce GEN-7), `ruff format --check` |
| PY-TOOL-3 | Type-check with mypy 2.4.0 in strict mode, baseline [`configs/python/mypy.ini`](../configs/python/mypy.ini) | [lint] mypy |

## 2. Modularity

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| PY-MOD-1 | Code must live in packages with a `pyproject.toml` ([PyPA spec](https://packaging.python.org/en/latest/specifications/pyproject-toml/)); a script is a thin `main()` entry point over package code | P-6 | [review] |
| PY-MOD-2 | A module must have no side effects at import: no I/O, no network, no global configuration, no logging setup. Work starts from `main()` under `if __name__ == "__main__":` | P-8 | [lint] ruff `PLW0603` (global statement); [review] |
| PY-MOD-3 | Imports must be absolute and at the top of the module; a circular import is a design defect, never patched with a local import | P-7 | [lint] ruff `I`, `E402`, `TID252` |
| PY-MOD-4 | A module's public API must be declared in `__all__` or by a leading underscore on everything private | P-7 | [review] |
| PY-MOD-5 | The standard library comes first. Each third-party dependency must be an exact pin with a hash, installed with `--require-hashes` or from a lock file (`pylock.toml`, [PEP 751](https://peps.python.org/pep-0751/)) | P-7 | [ci] install step |

## 3. Predictability

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| PY-PRE-1 | Every function, including private ones, must be annotated. mypy must pass with `--strict --warn-unreachable` ([mypy CLI](https://mypy.readthedocs.io/en/stable/command_line.html)) | P-4 | [lint] mypy, ruff `ANN` |
| PY-PRE-2 | Errors must be specific exception classes defined per package. Bare `except:` and `except Exception:` that does not re-raise must not be used | P-4 | [lint] ruff `E722`, `BLE001`, `TRY` |
| PY-PRE-3 | A resource (file, socket, process, lock, temporary directory) must be held in a `with` block | P-1 | [lint] ruff `SIM115`, `PLR1732` |
| PY-PRE-4 | A subprocess call must set `check=True` (or test `returncode`) and a `timeout` ([`subprocess`](https://docs.python.org/3/library/subprocess.html)) | P-2, P-4 | [lint] ruff `PLW1510`; [review] |
| PY-PRE-5 | Concurrency must be structured: `asyncio.TaskGroup` (3.11+) or `concurrent.futures` executors used as context managers. A task or thread must not outlive its starter | P-3 | [review] |
| PY-PRE-6 | Time, randomness and environment must be passed in; library code must not read `os.environ` or call `time.sleep` | P-5 | [review] |
| PY-PRE-7 | Datetimes must be timezone-aware | P-5 | [lint] ruff `DTZ` |
| PY-PRE-8 | Closed sets must be `enum.Enum` (or `StrEnum`), matched exhaustively with `match` and `assert_never` | P-4 | [lint] mypy |
| PY-PRE-9 | Each module logs through `logging.getLogger(__name__)`; handlers, levels and formats are set only in `main()` (PY-MOD-2). Values go in `%`-style arguments or `extra=`, never in an f-string message; inside `except`, use `logger.exception` (OBS-2, OBS-4) | P-8 | [lint] ruff `LOG`, `G`, `TRY400` |

## 4. Safety

| Id | Rule | Principle | Enforcer |
|---|---|---|---|
| PY-SAF-1 | A subprocess must take an argument list, never `shell=True`. The executable must be `sys.executable` or a full path from `shutil.which()` (on Windows, `cwd` and `env` do not change the `PATH` search) | P-9 | [lint] ruff `S602`, `S604`, `S605`, `S607` |
| PY-SAF-2 | `eval`, `exec`, `pickle` on untrusted data and `yaml.load` without a safe loader must not be used | P-9 | [lint] ruff `S102`, `S301`, `S506`, `S307` |
| PY-SAF-3 | Security-relevant random values must come from `secrets` | P-9 | [lint] ruff `S311` |
| PY-SAF-4 | Every text `open()` must pass `encoding="utf-8"`; before 3.15 the default is the locale encoding on Windows ([PEP 686](https://peps.python.org/pep-0686/)) | P-5 | [lint] ruff `PLW1514` |

## 5. Style

| Id | Rule | Enforcer |
|---|---|---|
| PY-STY-1 | Layout is `ruff format` output; naming follows [PEP 8](https://peps.python.org/pep-0008/) | [lint] ruff `N`, format |
| PY-STY-2 | Paths must use `pathlib`, not `os.path` string handling | [lint] ruff `PTH` |
| PY-STY-3 | New generic code should use the [PEP 695](https://peps.python.org/pep-0695/) syntax (`def f[T]`, `type Alias = …`) | [lint] ruff `UP` |
| PY-STY-4 | Data carriers should be `@dataclass(frozen=True, slots=True)` | [review] |
| PY-STY-5 | Output for humans uses `logging` or a returned value; `print` only in a `main()` | [lint] ruff `T20` |

## 6. Testing

| Id | Rule | Enforcer |
|---|---|---|
| PY-TST-1 | A repository must use one test framework: `unittest` (no dependency) or pytest with `--import-mode=importlib` and `strict = true` ([pytest good practices](https://docs.pytest.org/en/stable/explanation/goodpractices.html)) | [ci] |
| PY-TST-2 | Tests must pass on every supported platform and must not depend on locale, path separator or wall time | [ci] |
| PY-TST-3 | Temporary files must come from `tempfile` or the framework's fixture, inside the test's own directory | [review] |

## 7. Rule-to-enforcer map

| Rules | Check | Kind |
|---|---|---|
| PY-TOOL-2, PY-MOD-2, PY-MOD-3, PY-PRE-2 to PY-PRE-4, PY-PRE-7, PY-PRE-9, PY-STY-*, PY-SAF-* | ruff with the baseline rule set | lint |
| PY-TOOL-3, PY-PRE-1, PY-PRE-8 | mypy strict | lint |
| PY-MOD-5 | `pip install --require-hashes` or lock file install | ci |
| PY-TOOL-1, PY-TST-* | test matrix on Linux and Windows | ci |
| PY-MOD-1, PY-MOD-4, PY-PRE-5, PY-PRE-6 | rubric | review |
