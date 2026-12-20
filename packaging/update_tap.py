"""Point the Homebrew tap's cask at a published treat_pdf release (docs/specs/homebrew_tap.md).

Usage: uv run python packaging/update_tap.py <version>
Needs `gh` logged in with push rights to herneygarcia/homebrew-tap, and Homebrew.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from make_cask import VERSION, make_cask
from releases import (
    ReleaseError,
    asset_sha,
    asset_url,
    check_download,
    fetch_release,
    publish_file,
    run,
)

__all__ = ["ReleaseError", "asset_sha", "sha_from_release", "update_tap"]

TAP_REPO = "herneygarcia/homebrew-tap"
CHECK_TAP = "treatpdfcheck/check"  # throwaway local tap for `brew style`
CASK_FILE = Path("Casks") / "treat-pdf.rb"


def asset_name(version: str) -> str:
    return f"treat_pdf-{version}-macos-arm64.zip"


def sha_from_release(release: dict[str, Any], version: str) -> str:
    """The macOS zip's SHA-256, from the digest GitHub records for a published release."""
    return asset_sha(release, asset_name(version))


def check_style(cask: Path) -> None:
    """`brew style` on the cask, in a throwaway local tap that is removed afterwards."""
    env = {**os.environ, "HOMEBREW_DEVELOPER": "1", "HOMEBREW_NO_AUTO_UPDATE": "1"}
    run("brew", "tap-new", "--no-git", CHECK_TAP, env=env)
    try:
        tap_dir = Path(run("brew", "--repo", CHECK_TAP, env=env).strip())
        (tap_dir / "Casks").mkdir(exist_ok=True)
        shutil.copy(cask, tap_dir / "Casks" / cask.name)
        run("brew", "style", f"{CHECK_TAP}/{cask.stem}", env=env)
    finally:
        subprocess.run(["brew", "untap", CHECK_TAP], env=env, capture_output=True, check=False)


def update_tap(version: str) -> str:
    """Make, check, commit and push the cask for `version`; return what happened."""
    if not VERSION.fullmatch(version):
        raise ReleaseError(f"version must be X.Y.Z (digits), got {version!r}")
    sha256 = sha_from_release(fetch_release(version), version)

    def check(cask: Path) -> None:
        check_style(cask)
        check_download(asset_url(version, asset_name(version)), sha256)

    pushed = publish_file(
        TAP_REPO, CASK_FILE, make_cask(version, sha256), f"treat-pdf {version}", check
    )
    if not pushed:
        return f"{TAP_REPO} already points at {version}: nothing to do."
    return f"{TAP_REPO}: pushed treat-pdf {version}."


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        print(update_tap(argv[0]))
    except (ReleaseError, ValueError, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
