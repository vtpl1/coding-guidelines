"""Tests for the pre-commit gate: step order, failure handling, environment and the hook file."""

import ast
import contextlib
import importlib.machinery
import importlib.util
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType
from unittest import mock

from guidelines_check.cli import main
from guidelines_check.gate import (
    EXIT_ENVIRONMENT,
    EXIT_FAILED,
    EXIT_OK,
    GATED_PATHS,
    find_venv_bin,
    run_gate,
    uncommitted_paths,
)
from guidelines_check.gate import main as gate_main
from guidelines_check.gitref import GitError, run_git, run_program

SUFFIX = ".exe" if os.name == "nt" else ""
REPOSITORY = Path(__file__).resolve().parents[2]
EXPECTED_STEPS = [
    ("ruff check", ["ruff", "check", "--ignore-noqa", "tools", ".githooks/pre-commit"], "root"),
    ("ruff format", ["ruff", "format", "--check", "tools", ".githooks/pre-commit"], "root"),
    (
        "mypy",
        [
            "mypy",
            "--config-file",
            "../configs/python/mypy.ini",
            "guidelines_check",
            "tests",
            "../.githooks/pre-commit",
        ],
        "tools",
    ),
    ("unit tests", ["python", "-m", "unittest", "discover", "-s", "tests"], "tools"),
    ("guidelines_check", ["python", "-m", "guidelines_check"], "tools"),
    ("gate-weakening report", ["python", "-m", "guidelines_check", "report"], "tools"),
]


def _make_venv(root: Path, layout: str, tools: Sequence[str] = ("ruff", "mypy", "python")) -> Path:
    bin_dir = root / "tools" / ".venv" / layout
    bin_dir.mkdir(parents=True)
    for name in tools:
        program = bin_dir / f"{name}{SUFFIX}"
        program.write_bytes(b"")
        program.chmod(0o755)
    return bin_dir


@dataclass
class FakeRunner:
    """Stands in for ``run_program``: records every call and fails or times out on request.

    Git calls (the working-tree check) go to ``git_calls`` with their ``keep_index`` flag; every
    other call goes to ``calls``.
    """

    fail_at: str | None = None
    time_out_at: str | None = None
    cannot_start_at: str | None = None
    outputs: dict[str, bytes] = field(default_factory=dict)
    calls: list[tuple[list[str], Path, float]] = field(default_factory=list)
    git_calls: list[tuple[list[str], Path, bool]] = field(default_factory=list)

    def __call__(
        self, argv: Sequence[str], *, cwd: Path, timeout: float, keep_index: bool = False
    ) -> "subprocess.CompletedProcess[bytes]":
        name = Path(argv[0]).stem
        if name == "git":
            self.git_calls.append((list(argv), cwd, keep_index))
        else:
            self.calls.append((list(argv), cwd, timeout))
        key = " ".join([name, *argv[1:]])
        stdout = b"".join(data for fragment, data in self.outputs.items() if fragment in key)
        if self.cannot_start_at is not None and self.cannot_start_at in key:
            raise FileNotFoundError(2, "No such file or directory")
        if self.time_out_at is not None and self.time_out_at in key:
            raise subprocess.TimeoutExpired(list(argv), timeout)
        if self.fail_at is not None and self.fail_at in key:
            raise subprocess.CalledProcessError(1, list(argv), stdout, b"step stderr text\n")
        return subprocess.CompletedProcess(list(argv), 0, stdout, b"")


def _run_gate(root: Path, runner: FakeRunner, *, allow_dirty: bool = False) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    code = run_gate(root, runner, out, err, allow_dirty=allow_dirty)
    return code, out.getvalue(), err.getvalue()


def _labels(err: str) -> list[str]:
    prefix = "pre-commit: INFO: "
    return [line[len(prefix) :] for line in err.splitlines() if line.startswith(prefix)]


def _load_hook(path: Path) -> ModuleType:
    loader = importlib.machinery.SourceFileLoader("pre_commit_hook", str(path))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    assert spec is not None, path
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


class FindVenvBinTests(unittest.TestCase):
    def test_scripts_layout(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            bin_dir = _make_venv(Path(raw), "Scripts")
            self.assertEqual(find_venv_bin(Path(raw)), bin_dir)

    def test_bin_layout(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            bin_dir = _make_venv(Path(raw), "bin")
            self.assertEqual(find_venv_bin(Path(raw)), bin_dir)

    def test_no_venv(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            self.assertIsNone(find_venv_bin(Path(raw)))


class RunGateTests(unittest.TestCase):
    def test_steps_run_in_order_with_their_arguments(self) -> None:
        for layout in ("Scripts", "bin"):
            with self.subTest(layout=layout), tempfile.TemporaryDirectory() as raw:
                root = Path(raw)
                bin_dir = _make_venv(root, layout)
                runner = FakeRunner()
                code, _, err = _run_gate(root, runner)
                self.assertEqual(code, EXIT_OK)
                self.assertEqual(_labels(err), [label for label, _, _ in EXPECTED_STEPS])
                self.assertEqual(len(runner.calls), len(EXPECTED_STEPS))
                for (argv, cwd, timeout), (_, expected, where) in zip(
                    runner.calls, EXPECTED_STEPS, strict=True
                ):
                    self.assertEqual([Path(argv[0]).stem, *argv[1:]], expected)
                    self.assertEqual(Path(argv[0]).parent, bin_dir)
                    self.assertEqual(cwd, root if where == "root" else root / "tools")
                    self.assertGreater(timeout, 0)

    def test_first_failure_stops_the_gate_and_names_the_step(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            _make_venv(root, "Scripts")
            runner = FakeRunner(fail_at="mypy")
            code, _, err = _run_gate(root, runner)
            self.assertEqual(code, EXIT_FAILED)
            self.assertIn("pre-commit: ERROR: mypy failed", err)
            self.assertEqual(len(runner.calls), 3)
            self.assertEqual(_labels(err), ["ruff check", "ruff format", "mypy"])

    def test_failure_of_first_step_runs_nothing_else(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            _make_venv(root, "bin")
            runner = FakeRunner(fail_at="ruff check")
            code, _, err = _run_gate(root, runner)
            self.assertEqual(code, EXIT_FAILED)
            self.assertEqual(len(runner.calls), 1)
            self.assertIn("ruff check failed", err)

    def test_failing_step_output_is_shown(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            _make_venv(root, "bin")
            runner = FakeRunner(fail_at="unittest", outputs={"unittest": b"FAIL: test_x\n"})
            code, out, err = _run_gate(root, runner)
            self.assertEqual(code, EXIT_FAILED)
            self.assertIn("FAIL: test_x", out)
            self.assertIn("step stderr text", err)

    def test_timeout_fails_the_step_and_stops(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            _make_venv(root, "bin")
            runner = FakeRunner(time_out_at="ruff format")
            code, _, err = _run_gate(root, runner)
            self.assertEqual(code, EXIT_FAILED)
            self.assertIn("pre-commit: ERROR: ruff format timed out after 120s", err)
            self.assertEqual(len(runner.calls), 2)

    def test_program_that_cannot_start_fails_the_step(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            _make_venv(root, "bin")
            runner = FakeRunner(cannot_start_at="mypy")
            code, _, err = _run_gate(root, runner)
            self.assertEqual(code, EXIT_FAILED)
            self.assertIn("pre-commit: ERROR: mypy could not start", err)
            self.assertEqual(len(runner.calls), 3)

    def test_tool_output_is_flushed_before_the_error_line(self) -> None:
        events: list[str] = []

        class Recorder(io.StringIO):
            def write(self, text: str, /) -> int:
                events.append(f"write {text.strip()}")
                return super().write(text)

            def flush(self) -> None:
                events.append("flush")

        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            _make_venv(root, "bin")
            runner = FakeRunner(fail_at="mypy")
            code = run_gate(root, runner, Recorder(), Recorder())
            self.assertEqual(code, EXIT_FAILED)
            diagnostics = events.index("write step stderr text")
            error = events.index("write pre-commit: ERROR: mypy failed")
            self.assertIn("flush", events[diagnostics + 1 : error])

    def test_gate_runs_the_same_from_another_working_directory(self) -> None:
        with tempfile.TemporaryDirectory() as raw, tempfile.TemporaryDirectory() as elsewhere:
            repo = Path(raw) / "repo"
            repo.mkdir()
            _make_venv(repo, "bin")
            runner = FakeRunner()
            previous = Path.cwd()
            os.chdir(elsewhere)
            try:
                with (
                    contextlib.redirect_stdout(io.StringIO()),
                    contextlib.redirect_stderr(io.StringIO()),
                ):
                    code = gate_main(Path(os.path.relpath(repo)), runner)
            finally:
                os.chdir(previous)
            self.assertEqual(code, EXIT_OK)
            self.assertEqual(len(runner.calls), len(EXPECTED_STEPS))
            root = repo.resolve()
            for argv, cwd, _ in runner.calls:
                self.assertTrue(Path(argv[0]).is_absolute(), argv[0])
                self.assertIn(cwd, (root, root / "tools"))

    def test_report_output_is_printed(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            _make_venv(root, "Scripts")
            report = "# Gate-weakening report\n\nNothing weakened.\n"
            runner = FakeRunner(outputs={"guidelines_check report": report.encode("utf-8")})
            code, out, _ = _run_gate(root, runner)
            self.assertEqual(code, EXIT_OK)
            self.assertIn(report, out)

    def test_non_ascii_output_is_decoded(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            _make_venv(root, "bin")
            runner = FakeRunner(outputs={"ruff check": "café ✓\n".encode()})
            _, out, _ = _run_gate(root, runner)
            self.assertIn("café ✓", out)

    def test_missing_venv_exits_2_with_instructions_and_runs_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            runner = FakeRunner()
            code, _, err = _run_gate(Path(raw), runner)
            self.assertEqual(code, EXIT_ENVIRONMENT)
            self.assertEqual(runner.calls, [])
            self.assertIn("pre-commit: ERROR: tools/.venv is missing", err)
            self.assertIn("python -m venv tools/.venv", err)
            self.assertIn("--require-hashes -r tools/requirements-dev.txt", err)
            self.assertIn("tools/.venv/bin/python", err)

    def test_venv_without_a_tool_exits_2_naming_it(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            _make_venv(root, "bin", tools=("ruff", "python"))
            runner = FakeRunner()
            code, _, err = _run_gate(root, runner)
            self.assertEqual(code, EXIT_ENVIRONMENT)
            self.assertEqual(runner.calls, [])
            self.assertEqual(
                err,
                "pre-commit: ERROR: tools/.venv has no mypy; run: python -m venv tools/.venv && "
                "tools/.venv/Scripts/python -m pip install --require-hashes "
                "-r tools/requirements-dev.txt (POSIX: tools/.venv/bin/python)\n",
            )


_REAL_WHICH = shutil.which


def _which_without_git(name: str, path: str | None = None) -> str | None:
    return None if name == "git" else _REAL_WHICH(name, path=path)


_GIT_MISSING = "git is not installed or not on PATH"
_IDENTITY = ("-c", "user.name=t", "-c", "user.email=t@example.invalid")


def _committed_repo(root: Path) -> str:
    """Make ``root`` a git repository with README.md committed; return git's full path."""
    git = shutil.which("git")
    if git is None:
        raise AssertionError(_GIT_MISSING)
    (root / "guidelines").mkdir()
    (root / "README.md").write_bytes(b"one\n")
    run_git(root, "init", "-q")
    run_git(root, "add", ".")
    run_git(root, *_IDENTITY, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "base")
    return git


class WorkingTreeTests(unittest.TestCase):
    """The checks read the files on disk, so the gate refuses files that differ from the index."""

    def test_clean_tree_asks_git_with_the_hook_index_then_runs_every_step(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            _make_venv(root, "bin")
            runner = FakeRunner()
            code, _, _ = _run_gate(root, runner)
            self.assertEqual(code, EXIT_OK)
            self.assertEqual(len(runner.calls), len(EXPECTED_STEPS))
            commands = [argv[1:] for argv, _, _ in runner.git_calls]
            self.assertEqual(
                commands,
                [
                    ["--no-optional-locks", "diff", "--name-only", "-z", "--", *GATED_PATHS],
                    [
                        "--no-optional-locks",
                        "ls-files",
                        "--others",
                        "--exclude-standard",
                        "-z",
                        "--",
                        *GATED_PATHS,
                    ],
                ],
            )
            self.assertTrue(all(keep for _, _, keep in runner.git_calls))
            self.assertTrue(all(cwd == root for _, cwd, _ in runner.git_calls))

    def test_gated_paths_are_every_path_the_checks_read(self) -> None:
        self.assertEqual(
            GATED_PATHS,
            (
                "guidelines",
                "configs",
                "tools",
                "README.md",
                "CHANGELOG.md",
                "lint-suppressions.yaml",
                ".githooks",
            ),
        )

    def test_unstaged_change_fails_before_any_tool_runs(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            _make_venv(root, "bin")
            runner = FakeRunner(outputs={"diff --name-only": b"README.md\0tools/x.py\0"})
            code, _, err = _run_gate(root, runner)
            self.assertEqual(code, EXIT_FAILED)
            self.assertEqual(runner.calls, [])
            self.assertIn("pre-commit: ERROR: ", err)
            self.assertIn("unstaged changes: README.md, tools/x.py", err)
            self.assertIn("--allow-dirty", err)

    def test_untracked_file_fails_before_any_tool_runs(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            _make_venv(root, "bin")
            runner = FakeRunner(outputs={"ls-files --others": b"guidelines/new.md\0"})
            code, _, err = _run_gate(root, runner)
            self.assertEqual(code, EXIT_FAILED)
            self.assertEqual(runner.calls, [])
            self.assertIn("untracked files: guidelines/new.md", err)

    def test_allow_dirty_skips_the_check_and_says_so(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            _make_venv(root, "bin")
            runner = FakeRunner(outputs={"diff --name-only": b"README.md\0"})
            code, _, err = _run_gate(root, runner, allow_dirty=True)
            self.assertEqual(code, EXIT_OK)
            self.assertEqual(runner.git_calls, [])
            self.assertEqual(len(runner.calls), len(EXPECTED_STEPS))
            self.assertIn("pre-commit: WARNING: --allow-dirty", err)

    def test_git_failure_fails_the_gate(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            _make_venv(root, "bin")
            runner = FakeRunner(fail_at="diff --name-only")
            code, _, err = _run_gate(root, runner)
            self.assertEqual(code, EXIT_FAILED)
            self.assertEqual(runner.calls, [])
            self.assertIn("pre-commit: ERROR: cannot compare the working tree", err)

    def test_missing_git_exits_2(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            _make_venv(root, "bin")
            runner = FakeRunner()
            with mock.patch("guidelines_check.gate.shutil.which", _which_without_git):
                code, _, err = _run_gate(root, runner)
            self.assertEqual(code, EXIT_ENVIRONMENT)
            self.assertEqual(runner.calls, [])
            self.assertIn("git is not installed", err)

    def test_real_git_reports_unstaged_and_untracked_files_under_gated_paths(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            git = _committed_repo(root)
            self.assertEqual(uncommitted_paths(root, git, run_program), ([], []))
            (root / "README.md").write_bytes(b"two\n")
            run_git(root, "add", "README.md")
            (root / "notes.txt").write_bytes(b"outside the gated paths\n")
            self.assertEqual(uncommitted_paths(root, git, run_program), ([], []))
            (root / "README.md").write_bytes(b"three\n")
            (root / "guidelines" / "new.md").write_bytes(b"new\n")
            self.assertEqual(
                uncommitted_paths(root, git, run_program), (["README.md"], ["guidelines/new.md"])
            )

    def test_real_git_compares_against_the_index_the_hook_was_given(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            git = _committed_repo(root)
            (root / "README.md").write_bytes(b"two\n")
            other_index = root / ".git" / "other-index"
            shutil.copy(root / ".git" / "index", other_index)
            with mock.patch.dict(os.environ, {"GIT_INDEX_FILE": str(other_index)}):
                run_program(
                    [git, "-C", str(root), "add", "README.md"],
                    cwd=root,
                    timeout=30,
                    keep_index=True,
                )
                staged_elsewhere = uncommitted_paths(root, git, run_program)
            self.assertEqual(staged_elsewhere, ([], []))
            self.assertEqual(uncommitted_paths(root, git, run_program), (["README.md"], []))


class RunProgramTests(unittest.TestCase):
    def test_returns_stdout_bytes(self) -> None:
        result = run_program(
            [sys.executable, "-c", "import sys; sys.stdout.buffer.write(b'a\\r\\nb')"],
            cwd=Path.cwd(),
            timeout=30,
        )
        self.assertEqual(result.stdout, b"a\r\nb")

    def test_non_zero_exit_raises_with_output(self) -> None:
        code = "import sys; print('out'); sys.stderr.write('err'); sys.exit(3)"
        with self.assertRaises(subprocess.CalledProcessError) as caught:
            run_program([sys.executable, "-c", code], cwd=Path.cwd(), timeout=30)
        self.assertEqual(caught.exception.returncode, 3)
        self.assertEqual(caught.exception.stdout.strip(), b"out")
        self.assertEqual(caught.exception.stderr, b"err")

    def test_timeout_raises(self) -> None:
        with self.assertRaises(subprocess.TimeoutExpired):
            run_program(
                [sys.executable, "-c", "import time; time.sleep(30)"], cwd=Path.cwd(), timeout=0.5
            )

    def test_runs_in_the_given_directory(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            result = run_program(
                [sys.executable, "-c", "import os; print(os.getcwd())"], cwd=Path(raw), timeout=30
            )
            self.assertEqual(
                Path(result.stdout.decode("utf-8").strip()).resolve(), Path(raw).resolve()
            )

    def test_git_repository_variables_are_not_passed_on(self) -> None:
        code = "import os; print(os.environ.get('GIT_INDEX_FILE', 'unset'))"
        previous = os.environ.get("GIT_INDEX_FILE")
        os.environ["GIT_INDEX_FILE"] = "somewhere"
        try:
            result = run_program([sys.executable, "-c", code], cwd=Path.cwd(), timeout=30)
        finally:
            if previous is None:
                del os.environ["GIT_INDEX_FILE"]
            else:
                os.environ["GIT_INDEX_FILE"] = previous
        self.assertEqual(result.stdout.decode("utf-8").strip(), "unset")

    def test_keep_index_passes_on_only_the_hook_index(self) -> None:
        code = "import os; print(os.environ.get('GIT_INDEX_FILE'), os.environ.get('GIT_DIR'))"
        hook_env = {"GIT_INDEX_FILE": "somewhere", "GIT_DIR": "elsewhere"}
        with mock.patch.dict(os.environ, hook_env):
            result = run_program(
                [sys.executable, "-c", code], cwd=Path.cwd(), timeout=30, keep_index=True
            )
        self.assertEqual(result.stdout.decode("utf-8").split(), ["somewhere", "None"])


class GateCommandTests(unittest.TestCase):
    def test_gate_command_exits_2_without_a_venv(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            (root / "guidelines").mkdir()
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                code = main(["--root", str(root), "gate"])
            self.assertEqual(code, EXIT_ENVIRONMENT)
            self.assertIn("tools/.venv is missing", err.getvalue())

    def test_gate_command_accepts_allow_dirty(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            (root / "guidelines").mkdir()
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                code = main(["--root", str(root), "gate", "--allow-dirty"])
            self.assertEqual(code, EXIT_ENVIRONMENT)
            self.assertIn("tools/.venv is missing", err.getvalue())


class HookFileTests(unittest.TestCase):
    hook = REPOSITORY / ".githooks" / "pre-commit"

    def test_hook_is_a_python_script_found_through_env(self) -> None:
        first_line = self.hook.read_bytes().splitlines()[0]
        self.assertEqual(first_line, b"#!/usr/bin/env python3")

    def test_hook_is_executable_in_the_index(self) -> None:
        try:
            listing = run_git(REPOSITORY, "ls-files", "-s", "--", ".githooks/pre-commit")
        except GitError as failure:
            self.fail(f"cannot read the git index to check the hook's mode: {failure}")
        self.assertTrue(listing.startswith(b"100755 "), listing)

    def test_hook_compiles(self) -> None:
        source = self.hook.read_text(encoding="utf-8")
        compile(ast.parse(source, str(self.hook)), str(self.hook), "exec")

    def test_hook_names_the_python_it_needs(self) -> None:
        hook = _load_hook(self.hook)
        self.assertEqual(
            hook.old_python_message((3, 11, 9)),
            "needs Python 3.12 or later on the path as python3, found 3.11.9",
        )
        self.assertEqual(hook.old_python_message((3, 12, 0)), "")
        self.assertEqual(hook.old_python_message((3, 14, 7)), "")

    def test_hook_without_a_venv_exits_2_with_instructions(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            (root / ".githooks").mkdir()
            (root / "guidelines").mkdir()
            shutil.copy(self.hook, root / ".githooks" / "pre-commit")
            shutil.copytree(
                REPOSITORY / "tools" / "guidelines_check",
                root / "tools" / "guidelines_check",
                ignore=shutil.ignore_patterns("__pycache__"),
            )
            with self.assertRaises(subprocess.CalledProcessError) as caught:
                run_program(
                    [sys.executable, str(root / ".githooks" / "pre-commit")], cwd=root, timeout=60
                )
            self.assertEqual(caught.exception.returncode, EXIT_ENVIRONMENT)
            self.assertIn(b"tools/.venv is missing", caught.exception.stderr)
