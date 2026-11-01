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
        self, argv: Sequence[str], /, *, cwd: Path, timeout: float, keep_index: bool = False
    ) -> "subprocess.CompletedProcess[bytes]":
        """Run ``argv`` in ``cwd``; raise ``CalledProcessError`` or ``TimeoutExpired``.

        ``keep_index`` passes the hook's ``GIT_INDEX_FILE`` on to the program.
        """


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
_GIT_SECONDS = 30
GATED_PATHS = (
    "guidelines",
    "configs",
    "tools",
    "README.md",
    "CHANGELOG.md",
    "lint-suppressions.yaml",
    ".githooks",
)
"""The paths the gate's steps read from the working tree (the checks, the report, the tools)."""
_ALLOW_DIRTY = "--allow-dirty"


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


def _venv_tools(root: Path, err: TextIO) -> dict[str, str] | None:
    """Return the full path of each required tool in ``tools/.venv``, or None after an error."""
    bin_dir = find_venv_bin(root)
    if bin_dir is None:
        _log(err, "ERROR", f"tools/.venv is missing; run: {_SETUP}")
        return None
    tools, missing = _locate_tools(bin_dir)
    if missing:
        _log(err, "ERROR", f"tools/.venv has no {', '.join(missing)}; run: {_SETUP}")
        return None
    return tools


def uncommitted_paths(root: Path, git: str, runner: Runner) -> tuple[list[str], list[str]]:
    """Return the files under ``GATED_PATHS`` with unstaged changes, and those untracked.

    Git compares against the index the hook was given (``keep_index``), takes no optional locks
    and honours the ignore files. Raises what ``runner`` raises.
    """
    found: list[list[str]] = []
    for command in (
        ("diff", "--name-only", "-z"),
        ("ls-files", "--others", "--exclude-standard", "-z"),
    ):
        argv = (git, "--no-optional-locks", *command, "--", *GATED_PATHS)
        result = runner(argv, cwd=root, timeout=_GIT_SECONDS, keep_index=True)
        names = (result.stdout or b"").decode("utf-8", errors="replace").split("\0")
        found.append([name for name in names if name])
    return found[0], found[1]


def _working_tree_matches(root: Path, runner: Runner, err: TextIO) -> int:
    """Return EXIT_OK when no file the steps read differs from the index, else the exit code."""
    git = shutil.which("git")
    if git is None:
        _log(err, "ERROR", "git is not installed or not on PATH")
        return EXIT_ENVIRONMENT
    try:
        unstaged, untracked = uncommitted_paths(root, git, runner)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError) as failure:
        _log(err, "ERROR", f"cannot compare the working tree with the index: {failure}")
        return EXIT_FAILED
    if not unstaged and not untracked:
        return EXIT_OK
    found = []
    if unstaged:
        found.append(f"unstaged changes: {', '.join(unstaged)}")
    if untracked:
        found.append(f"untracked files: {', '.join(untracked)}")
    _log(
        err,
        "ERROR",
        "the checks read the working tree, so it must match what is committed; "
        f"{'; '.join(found)}. Stage them, or set them aside with "
        "'git stash push --keep-index --include-untracked' and commit again. To check the "
        f"working tree as it is, run 'python -m guidelines_check gate {_ALLOW_DIRTY}' from tools/",
    )
    return EXIT_FAILED


def run_gate(
    root: Path, runner: Runner, out: TextIO, err: TextIO, *, allow_dirty: bool = False
) -> int:
    """Run every gate step from ``root`` through ``runner``; return the hook's exit code.

    Before the steps, the gate fails when a file under ``GATED_PATHS`` has unstaged changes or is
    untracked, because the steps read the working tree, not the commit; ``allow_dirty`` skips
    that check with a warning. Output: each step's own output (standard output to ``out``,
    standard error to ``err``) and ``pre-commit: LEVEL: message`` lines to ``err``. Exit codes:
    0 all steps passed; 1 the working tree differs from the index, or a step failed or timed out
    (later steps do not run); 2 ``tools/.venv``, a tool in it, or git is missing.
    """
    tools = _venv_tools(root, err)
    if tools is None:
        return EXIT_ENVIRONMENT
    if allow_dirty:
        _log(err, "WARNING", f"{_ALLOW_DIRTY}: checking the working tree, not the commit")
    else:
        status = _working_tree_matches(root, runner, err)
        if status != EXIT_OK:
            return status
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


def main(root: Path, runner: Runner = run_program, *, allow_dirty: bool = False) -> int:
    """Run the gate for the repository at ``root`` on the real standard streams.

    Returns the hook's exit code (see ``run_gate``). Tool output that the console's code page
    cannot show is replaced, not raised as an error.
    """
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(errors="replace")
    return run_gate(root.resolve(), runner, sys.stdout, sys.stderr, allow_dirty=allow_dirty)


__all__ = [
    "EXIT_ENVIRONMENT",
    "EXIT_FAILED",
    "EXIT_OK",
    "GATED_PATHS",
    "Runner",
    "Step",
    "build_steps",
    "find_venv_bin",
    "main",
    "run_gate",
    "uncommitted_paths",
]
