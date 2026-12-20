"""Point the Scoop bucket's manifest at a published treat_pdf release
(docs/specs/windows_install.md).

Usage: uv run python packaging/update_bucket.py <version>
Needs `gh` logged in with push rights to herneygarcia/scoop-bucket.
"""

import sys
from pathlib import Path

from make_cask import VERSION
from make_scoop_manifest import make_manifest
from releases import ReleaseError, asset_sha, asset_url, check_download, fetch_release, publish_file

BUCKET_REPO = "herneygarcia/scoop-bucket"
MANIFEST_FILE = Path("bucket") / "treat-pdf.json"
CI_URL = f"https://github.com/{BUCKET_REPO}/actions"


def asset_name(version: str) -> str:
    return f"treat_pdf-{version}-windows-x64.exe"


def update_bucket(version: str) -> str:
    """Make, check, commit and push the manifest for `version`; return what happened."""
    if not VERSION.fullmatch(version):
        raise ReleaseError(f"version must be X.Y.Z (digits), got {version!r}")
    name = asset_name(version)
    sha256 = asset_sha(fetch_release(version), name)
    pushed = publish_file(
        BUCKET_REPO,
        MANIFEST_FILE,
        make_manifest(version, sha256),
        f"treat-pdf {version}",
        lambda _manifest: check_download(asset_url(version, name), sha256),
    )
    if not pushed:
        return f"{BUCKET_REPO} already points at {version}: nothing to do."
    return f"{BUCKET_REPO}: pushed treat-pdf {version}. Windows install test: {CI_URL}"


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        print(update_bucket(argv[0]))
    except (ReleaseError, ValueError, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
