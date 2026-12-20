"""Write output files: check every path first, never overwrite without force."""

from collections.abc import Sequence
from pathlib import Path


class OutputExistsError(Exception):
    def __init__(self, path: Path) -> None:
        super().__init__(f"{path} already exists (use --force to overwrite).")


class OutputWriteError(Exception):
    def __init__(self, path: Path, reason: str) -> None:
        super().__init__(f"cannot write {path}: {reason}")


def write_all(files: Sequence[tuple[Path, bytes]], *, force: bool) -> None:
    """Write every (path, data). Unless force, refuse before writing if any path exists."""
    if not force:
        for path, _ in files:
            if path.exists():
                raise OutputExistsError(path)
    for path, data in files:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        except OSError as exc:
            raise OutputWriteError(path, exc.strerror or str(exc)) from exc
