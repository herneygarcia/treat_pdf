"""Shared by update_tap.py and update_bucket.py: read a published treat_pdf release from
GitHub, check a download, and commit a package file to a repo with your `gh` login."""

import hashlib
import json
import subprocess
import tempfile
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import Any

REPO = "herneygarcia/treat_pdf"


class ReleaseError(Exception):
    """The release, or a step that publishes it, can't go on."""


def asset_url(version: str, name: str) -> str:
    return f"https://github.com/{REPO}/releases/download/v{version}/{name}"


def asset_sha(release: dict[str, Any], name: str) -> str:
    """The SHA-256 GitHub records for file `name` of a published release."""
    tag = release.get("tag_name", "the release")
    if release.get("draft"):
        raise ReleaseError(f"{tag} is a draft: publish it first")
    if release.get("prerelease"):
        raise ReleaseError(f"{tag} is a pre-release: only published releases are used")
    asset = next((a for a in release.get("assets", []) if a.get("name") == name), None)
    if asset is None:
        raise ReleaseError(f"{tag} has no {name}")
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
    """Download `url` and compare its SHA-256, as Homebrew and Scoop do on install."""
    digest = hashlib.sha256()
    with urllib.request.urlopen(url, timeout=60) as response:
        while chunk := response.read(1 << 20):
            digest.update(chunk)
    if digest.hexdigest() != sha256:
        raise ReleaseError(f"{url} has SHA-256 {digest.hexdigest()}, expected {sha256}")


def publish_file(
    repo: str,
    path: Path,
    text: str,
    message: str,
    check: Callable[[Path], None],
) -> bool:
    """Clone `repo`, write `text` to `path` in it, run `check` on the file, then commit
    `message` and push. False (nothing pushed) when the file already has that text."""
    with tempfile.TemporaryDirectory() as tmp:
        clone = Path(tmp) / "repo"
        run("gh", "repo", "clone", repo, str(clone), "--", "--quiet", "--depth", "1")
        target = clone / path
        if target.is_file() and target.read_text("utf-8") == text:
            return False
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, "utf-8")
        check(target)
        run("git", "add", str(path), cwd=clone)
        run("git", "commit", "--quiet", "-m", message, cwd=clone)
        run("git", "push", "--quiet", cwd=clone)
    return True
