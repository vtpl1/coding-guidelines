"""Read the guidelines repository as it was at a git ref."""

import os
import shutil
import subprocess
from pathlib import Path

from guidelines_check.model import Repo
from guidelines_check.parse import decode_text, in_scope, repo_from_files

_TIMEOUT_SECONDS = 30
_REPOSITORY_ENV = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY")


class GitError(Exception):
    """Git failed or could not run; the message carries git's own error text."""

    def __init__(self, message: str, returncode: int | None = None, stderr: str = "") -> None:
        super().__init__(message)
        self.returncode = returncode
        self.stderr = stderr


class RefError(GitError):
    """The ref does not name a commit; ``ref`` is the text the caller gave."""

    def __init__(self, ref: str) -> None:
        super().__init__(f"git ref not found: {ref}")
        self.ref = ref


def _git(root: Path, *args: str) -> bytes:
    """Run git in ``root`` and return its stdout; raise ``GitError`` if it fails."""
    executable = shutil.which("git")
    if executable is None:
        raise GitError("git is not installed or not on PATH")
    env = {name: value for name, value in os.environ.items() if name not in _REPOSITORY_ENV}
    try:
        result = subprocess.run(  # noqa: S603 - argument list, resolved executable
            [executable, "-C", str(root), *args],
            check=True,
            capture_output=True,
            timeout=_TIMEOUT_SECONDS,
            env=env,
        )
    except subprocess.TimeoutExpired as failure:
        raise GitError(f"git {args[0]} timed out after {_TIMEOUT_SECONDS}s") from failure
    except subprocess.CalledProcessError as failure:
        stderr = failure.stderr.decode("utf-8", errors="replace").strip()
        message = f"git {args[0]} failed (exit {failure.returncode}): {stderr}"
        raise GitError(message, failure.returncode, stderr) from failure
    return result.stdout


def load_repo_at(root: Path, ref: str) -> Repo:
    """Read the files the checks need as of ``ref``, with the same paths as ``load_repo``.

    Raises ``RefError`` only when ``ref`` is unknown (or spelled like a git option);
    any other git failure raises ``GitError`` carrying git's stderr.
    """
    if ref.startswith("-"):
        raise RefError(ref)
    try:
        commit = _git(root, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
    except GitError as failure:
        if failure.returncode == 1 and not failure.stderr:
            raise RefError(ref) from failure
        raise
    sha = commit.decode("ascii").strip()
    listing = _git(root, "ls-tree", "-r", "-z", "--name-only", sha).decode("utf-8")
    files: dict[Path, str] = {}
    for relative in sorted(name for name in listing.split("\0") if in_scope(name)):
        files[root / relative] = decode_text(_git(root, "show", f"{sha}:{relative}"))
    return repo_from_files(root, files)


def default_base(root: Path) -> str:
    """Return the newest tag reachable from ``HEAD``; raise ``GitError`` if git cannot say."""
    try:
        output = _git(root, "describe", "--tags", "--abbrev=0")
    except GitError as failure:
        raise GitError(f"cannot find a base tag (pass --base REF): {failure}") from failure
    return output.decode("utf-8").strip()
