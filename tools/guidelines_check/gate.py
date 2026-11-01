"""The pre-commit gate: lint, type-check, test and self-check this repository, in order."""

import io
import shutil
import subprocess
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, TextIO

from guidelines_check.gitref import run_program

EXIT_OK = 0
EXIT_FAILED = 1
EXIT_ENVIRONMENT = 2


class Runner(Protocol):
    """Starts one program and returns its output; ``run_program`` is the real one."""

    def __call__(
        self, argv: Sequence[str], /, *, cwd: Path, timeout: float
    ) -> "subprocess.CompletedProcess[bytes]":
        """Run ``argv`` in ``cwd``; raise ``CalledProcessError`` or ``TimeoutExpired``."""


_VENV_LAYOUTS = ("Scripts", "bin")
_REQUIRED_TOOLS = ("ruff", "mypy", "python")
_SETUP = (
    "python -m venv tools/.venv && tools/.venv/Scripts/python -m pip install --require-hashes "
    "-r tools/requirements-dev.txt (POSIX: tools/.venv/bin/python)"
)
_HOOK = ".githooks/pre-commit"
_LINTED = ("tools", _HOOK)  # ruff reads .githooks/ruff.toml for the hook
_FAST_SECONDS = 120
_SLOW_SECONDS = 600


@dataclass(frozen=True, slots=True)
class Step:
    """One gate step: a label, the program and its arguments, where to run it, a time limit."""

    label: str
    argv: tuple[str, ...]
    cwd: Path
    timeout: float


def find_venv_bin(root: Path) -> Path | None:
    """Return the script directory of ``root/tools/.venv`` (``Scripts`` or ``bin``), or None."""
    for layout in _VENV_LAYOUTS:
        candidate = root / "tools" / ".venv" / layout
        if candidate.is_dir():
            return candidate
    return None


def _log(stream: TextIO, level: str, message: str) -> None:
    stream.write(f"pre-commit: {level}: {message}\n")


def _locate_tools(bin_dir: Path) -> tuple[dict[str, str], list[str]]:
    """Return the full path of each required tool in ``bin_dir`` and the names not found."""
    found: dict[str, str] = {}
    missing: list[str] = []
    for name in _REQUIRED_TOOLS:
        path = shutil.which(name, path=str(bin_dir))
        if path is None:
            missing.append(name)
        else:
            found[name] = path
    return found, missing


def build_steps(root: Path, tools: dict[str, str]) -> list[Step]:
    """Return the gate steps in the order they run; ``tools`` maps tool name to full path."""
    ruff, mypy, python = tools["ruff"], tools["mypy"], tools["python"]
    package_root = root / "tools"
    return [
        Step("ruff check", (ruff, "check", "--ignore-noqa", *_LINTED), root, _FAST_SECONDS),
        Step("ruff format", (ruff, "format", "--check", *_LINTED), root, _FAST_SECONDS),
        Step(
            "mypy",
            (
                mypy,
                "--config-file",
                "../configs/python/mypy.ini",
                "guidelines_check",
                "tests",
                f"../{_HOOK}",
            ),
            package_root,
            _SLOW_SECONDS,
        ),
        Step(
            "unit tests",
            (python, "-m", "unittest", "discover", "-s", "tests"),
            package_root,
            _SLOW_SECONDS,
        ),
        Step("guidelines_check", (python, "-m", "guidelines_check"), package_root, _FAST_SECONDS),
        Step(
            "gate-weakening report",
            (python, "-m", "guidelines_check", "report"),
            package_root,
            _FAST_SECONDS,
        ),
    ]


def _relay(stdout: bytes | None, stderr: bytes | None, out: TextIO, err: TextIO) -> None:
    out.write((stdout or b"").decode("utf-8", errors="replace"))
    out.flush()
    err.write((stderr or b"").decode("utf-8", errors="replace"))
    err.flush()


def run_gate(root: Path, runner: Runner, out: TextIO, err: TextIO) -> int:
    """Run every gate step from ``root`` through ``runner``; return the hook's exit code.

    Output: each step's own output (standard output to ``out``, standard error to ``err``) and
    ``pre-commit: LEVEL: message`` lines to ``err``. Exit codes: 0 all steps passed; 1 a step
    failed or timed out (later steps do not run); 2 ``tools/.venv`` or a tool in it is missing.
    """
    bin_dir = find_venv_bin(root)
    if bin_dir is None:
        _log(err, "ERROR", f"tools/.venv is missing; run: {_SETUP}")
        return EXIT_ENVIRONMENT
    tools, missing = _locate_tools(bin_dir)
    if missing:
        _log(err, "ERROR", f"tools/.venv has no {', '.join(missing)}; run: {_SETUP}")
        return EXIT_ENVIRONMENT
    for step in build_steps(root, tools):
        _log(err, "INFO", step.label)
        try:
            result = runner(step.argv, cwd=step.cwd, timeout=step.timeout)
        except subprocess.TimeoutExpired as failure:
            _relay(failure.stdout, failure.stderr, out, err)
            _log(err, "ERROR", f"{step.label} timed out after {step.timeout:g}s")
            return EXIT_FAILED
        except subprocess.CalledProcessError as failure:
            _relay(failure.stdout, failure.stderr, out, err)
            _log(err, "ERROR", f"{step.label} failed")
            return EXIT_FAILED
        except OSError as failure:
            _log(err, "ERROR", f"{step.label} could not start: {failure}")
            return EXIT_FAILED
        _relay(result.stdout, result.stderr, out, err)
    return EXIT_OK


def main(root: Path, runner: Runner = run_program) -> int:
    """Run the gate for the repository at ``root`` on the real standard streams.

    Returns the hook's exit code (see ``run_gate``). Tool output that the console's code page
    cannot show is replaced, not raised as an error.
    """
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(errors="replace")
    return run_gate(root.resolve(), runner, sys.stdout, sys.stderr)


__all__ = [
    "EXIT_ENVIRONMENT",
    "EXIT_FAILED",
    "EXIT_OK",
    "Runner",
    "Step",
    "build_steps",
    "find_venv_bin",
    "main",
    "run_gate",
]
