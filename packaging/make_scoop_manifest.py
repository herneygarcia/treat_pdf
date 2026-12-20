"""Write the Scoop manifest for a treat_pdf release (docs/specs/windows_install.md).

Usage: python packaging/make_scoop_manifest.py <version> <sha256> [output]
<version> is X.Y.Z; <sha256> is the checksum of treat_pdf-<version>-windows-x64.exe.
Prints the manifest, or writes it to [output].
"""

import json
import sys
from pathlib import Path

from make_cask import SHA256, VERSION

URL = (
    "https://github.com/herneygarcia/treat_pdf/releases/download/"
    "v{version}/treat_pdf-{version}-windows-x64.exe#/treat_pdf.exe"
)


def make_manifest(version: str, sha256: str) -> str:
    """The manifest text; raises ValueError naming the bad input."""
    if not VERSION.fullmatch(version):
        raise ValueError(f"version must be X.Y.Z (digits), got {version!r}")
    sha256 = sha256.lower()
    if not SHA256.fullmatch(sha256):
        raise ValueError(f"sha256 must be 64 hex characters, got {sha256!r}")
    manifest = {
        "version": version,
        "description": "Merge and split PDF files on your own computer",
        "homepage": "https://github.com/herneygarcia/treat_pdf",
        "architecture": {"64bit": {"url": URL.format(version=version), "hash": sha256}},
        "shortcuts": [["treat_pdf.exe", "treat_pdf"]],
    }
    return json.dumps(manifest, indent=4) + "\n"


def main(argv: list[str]) -> int:
    if len(argv) not in (2, 3):
        print(__doc__, file=sys.stderr)
        return 2
    try:
        manifest = make_manifest(argv[0], argv[1])
    except ValueError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    if len(argv) == 3:
        out = Path(argv[2])
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(manifest, "utf-8")
    else:
        sys.stdout.write(manifest)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
