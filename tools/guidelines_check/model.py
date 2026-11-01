"""Data types shared by the parser, the checks and the command line."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class Rule:
    """One rule row of a guideline table."""

    id: str
    path: Path
    line: int
    text: str
    principle: str | None
    enforcer: str
    withdrawn: bool


@dataclass(frozen=True, slots=True)
class Finding:
    """One defect reported by a check."""

    check: str
    path: Path
    line: int
    message: str

    def render(self, root: Path) -> str:
        """Return ``<relative path>:<line>: [<check>] <message>``."""
        try:
            shown = self.path.relative_to(root)
        except ValueError:
            shown = self.path
        return f"{shown.as_posix()}:{self.line}: [{self.check}] {self.message}"


@dataclass(frozen=True)
class Repo:
    """The files of a guidelines repository and the rules parsed from them."""

    root: Path
    files: dict[Path, str]
    rules: tuple[Rule, ...]
