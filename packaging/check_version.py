"""Fail a release whose tag is not v<version from pyproject.toml>.

Usage: python packaging/check_version.py <tag> [pyproject.toml]
"""

import sys
import tomllib
from pathlib import Path

DEFAULT_PYPROJECT = Path(__file__).resolve().parents[1] / "pyproject.toml"


def main(argv: list[str]) -> int:
    if not 1 <= len(argv) <= 2:
        print(__doc__, file=sys.stderr)
        return 2
    tag = argv[0]
    pyproject = Path(argv[1]) if len(argv) == 2 else DEFAULT_PYPROJECT
    version = tomllib.loads(pyproject.read_text("utf-8"))["project"]["version"]
    if tag != f"v{version}":
        print(
            f"Tag {tag} does not match pyproject.toml version {version} (expected v{version}).",
            file=sys.stderr,
        )
        return 1
    print(f"Tag {tag} matches version {version}.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
