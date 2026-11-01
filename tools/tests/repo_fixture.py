"""Build small throwaway repositories for tests."""

from pathlib import Path


def make_repo(tmp: Path, files: dict[str, str]) -> Path:
    """Write ``files`` (relative path to text) under ``tmp`` and return ``tmp``.

    Text is written byte for byte, so a test controls line endings and a BOM.
    """
    for relative, text in files.items():
        target = tmp / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(text.encode("utf-8"))
    return tmp
