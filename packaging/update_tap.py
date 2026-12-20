"""Point the Homebrew tap's cask at a published treat_pdf release (docs/specs/homebrew_tap.md).

Usage: uv run python packaging/update_tap.py <version>
Needs `gh` logged in with push rights to herneygarcia/homebrew-tap, and Homebrew.
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path
from typing import Any

from make_cask import VERSION, make_cask

REPO = "herneygarcia/treat_pdf"
TAP_REPO = "herneygarcia/homebrew-tap"
CHECK_TAP = "treatpdfcheck/check"  # throwaway local tap for `brew style`
CASK_FILE = Path("Casks") / "treat-pdf.rb"


class ReleaseError(Exception):
    """The release can't be used for the cask."""


def asset_name(version: str) -> str:
    return f"treat_pdf-{version}-macos-arm64.zip"


def asset_url(version: str) -> str:
    return f"https://github.com/{REPO}/releases/download/v{version}/{asset_name(version)}"


def sha_from_release(release: dict[str, Any], version: str) -> str:
    """The macOS zip's SHA-256, from the digest GitHub records for a published release."""
    if release.get("draft"):
        raise ReleaseError(f"v{version} is a draft: publish it first")
    if release.get("prerelease"):
        raise ReleaseError(f"v{version} is a pre-release: the cask only follows releases")
    name = asset_name(version)
    asset = next((a for a in release.get("assets", []) if a.get("name") == name), None)
    if asset is None:
        raise ReleaseError(f"v{version} has no {name}")
    digest = asset.get("digest") or ""
    if not digest.startswith("sha256:"):
        raise ReleaseError(f"GitHub has no SHA-256 digest for {name}")
    return str(digest.removeprefix("sha256:"))


def run(*cmd: str, cwd: Path | None = None, env: dict[str, str] | None = None) -> str:
    result = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise ReleaseError(f"`{' '.join(cmd)}` failed:\n{result.stderr.strip()}")
    return result.stdout


def fetch_release(version: str) -> dict[str, Any]:
    try:
        data: dict[str, Any] = json.loads(
            run("gh", "api", f"repos/{REPO}/releases/tags/v{version}")
        )
    except ReleaseError as error:
        raise ReleaseError(f"release v{version} not found on {REPO}") from error
    return data


def check_download(url: str, sha256: str) -> None:
    """Download `url` and compare its SHA-256: what `brew fetch` would check."""
    digest = hashlib.sha256()
    with urllib.request.urlopen(url, timeout=60) as response:
        while chunk := response.read(1 << 20):
            digest.update(chunk)
    if digest.hexdigest() != sha256:
        raise ReleaseError(f"{url} has SHA-256 {digest.hexdigest()}, the cask says {sha256}")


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
    with tempfile.TemporaryDirectory() as tmp:
        tap = Path(tmp) / "tap"
        run("gh", "repo", "clone", TAP_REPO, str(tap), "--", "--quiet", "--depth", "1")
        cask_path = tap / CASK_FILE
        cask = make_cask(version, sha256)
        if cask_path.is_file() and cask_path.read_text("utf-8") == cask:
            return f"{TAP_REPO} already points at {version}: nothing to do."
        cask_path.parent.mkdir(exist_ok=True)
        cask_path.write_text(cask, "utf-8")
        check_style(cask_path)
        check_download(asset_url(version), sha256)
        run("git", "add", str(CASK_FILE), cwd=tap)
        run("git", "commit", "--quiet", "-m", f"treat-pdf {version}", cwd=tap)
        run("git", "push", "--quiet", cwd=tap)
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
