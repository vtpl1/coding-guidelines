"""Read the guidelines repository as it was at a git ref."""

import os
import shutil
import subprocess
from collections.abc import Sequence
from pathlib import Path

from guidelines_check.model import Repo
from guidelines_check.parse import decode_text, in_scope, repo_from_files

_TIMEOUT_SECONDS = 30
_INDEX_ENV = "GIT_INDEX_FILE"
_REPOSITORY_ENV = ("GIT_DIR", "GIT_WORK_TREE", _INDEX_ENV, "GIT_OBJECT_DIRECTORY")


class GitError(Exception):
    """Git failed or could not run; the message carries git's own error text."""

    def __init__(self, message: str, returncode: int | None = None, stderr: str = "") -> None:
        super().__init__(message)
        self.returncode = returncode
        self.stderr = stderr


class GitMissingError(GitError):
    """The ``git`` executable is not on the search path."""

    def __init__(self) -> None:
        super().__init__("git is not installed or not on PATH")


class GitTimeoutError(GitError):
    """A git command did not finish within the time limit."""

    def __init__(self, subcommand: str, seconds: int) -> None:
        super().__init__(f"git {subcommand} timed out after {seconds}s")


class GitFailedError(GitError):
    """A git command exited with a non-zero status."""

    def __init__(self, subcommand: str, returncode: int, stderr: str) -> None:
        super().__init__(
            f"git {subcommand} failed (exit {returncode}): {stderr}", returncode, stderr
        )


class BaseTagError(GitError):
    """No tag could be found to compare against."""

    def __init__(self, cause: GitError) -> None:
        super().__init__(f"cannot find a base tag (pass --base REF): {cause}")


class RefError(GitError):
    """The ref does not name a commit; ``ref`` is the text the caller gave."""

    def __init__(self, ref: str) -> None:
        super().__init__(f"git ref not found: {ref}")
        self.ref = ref


def run_program(
    argv: Sequence[str], *, cwd: Path, timeout: float, keep_index: bool = False
) -> "subprocess.CompletedProcess[bytes]":
    """Run ``argv`` (an executable's full path, then its arguments) in ``cwd``; return its output.

    The one place in this package that starts a program: no shell, a timeout, and the environment
    without the variables that point git at another repository (a git hook sets them).
    ``keep_index`` passes ``GIT_INDEX_FILE`` on, so git compares against the index the commit is
    made from (``git commit -a`` hands the hook a temporary index). Raises
    ``subprocess.CalledProcessError`` on a non-zero exit and ``subprocess.TimeoutExpired`` when
    the program does not finish in ``timeout`` seconds; both carry the captured output as bytes.
    """
    dropped = set(_REPOSITORY_ENV) - ({_INDEX_ENV} if keep_index else set())
    env = {name: value for name, value in os.environ.items() if name not in dropped}
    return subprocess.run(
        list(argv),
        check=True,
        capture_output=True,
        timeout=timeout,
        env=env,
        cwd=cwd,
    )


def run_git(root: Path, *args: str) -> bytes:
    """Run git in ``root`` and return its stdout; raise ``GitError`` if it fails."""
    executable = shutil.which("git")
    if executable is None:
        raise GitMissingError
    try:
        result = run_program(
            [executable, "-C", str(root), *args], cwd=root, timeout=_TIMEOUT_SECONDS
        )
    except subprocess.TimeoutExpired as failure:
        raise GitTimeoutError(args[0], _TIMEOUT_SECONDS) from failure
    except subprocess.CalledProcessError as failure:
        stderr = failure.stderr.decode("utf-8", errors="replace").strip()
        raise GitFailedError(args[0], failure.returncode, stderr) from failure
    return result.stdout


def load_repo_at(root: Path, ref: str) -> Repo:
    """Read the files the checks need as of ``ref``, with the same paths as ``load_repo``.

    Raises ``RefError`` only when ``ref`` is unknown (or spelled like a git option);
    any other git failure raises ``GitError`` carrying git's stderr.
    """
    if ref.startswith("-"):
        raise RefError(ref)
    try:
        commit = run_git(root, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
    except GitError as failure:
        if failure.returncode == 1 and not failure.stderr:
            raise RefError(ref) from failure
        raise
    sha = commit.decode("ascii").strip()
    listing = run_git(root, "ls-tree", "-r", "-z", "--name-only", sha).decode("utf-8")
    files: dict[Path, str] = {}
    for relative in sorted(name for name in listing.split("\0") if in_scope(name)):
        files[root / relative] = decode_text(run_git(root, "show", f"{sha}:{relative}"))
    return repo_from_files(root, files)


def default_base(root: Path) -> str:
    """Return the newest tag reachable from ``HEAD``; raise ``GitError`` if git cannot say."""
    try:
        output = run_git(root, "describe", "--tags", "--abbrev=0")
    except GitError as failure:
        raise BaseTagError(failure) from failure
    return output.decode("utf-8").strip()
