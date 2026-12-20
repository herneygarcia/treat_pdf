"""Write the Homebrew cask for a treat_pdf release (docs/specs/homebrew_tap.md).

Usage: python packaging/make_cask.py <version> <sha256> [output]
<version> is X.Y.Z; <sha256> is the checksum of treat_pdf-<version>-macos-arm64.zip.
Prints the cask, or writes it to [output].
"""

import re
import sys
from pathlib import Path

CASK = """\
cask "treat-pdf" do
  version "{version}"
  sha256 "{sha256}"

  url "https://github.com/herneygarcia/treat_pdf/releases/download/v#{{version}}/treat_pdf-#{{version}}-macos-arm64.zip"
  name "treat_pdf"
  desc "Merge and split PDF files on your own computer"
  homepage "https://github.com/herneygarcia/treat_pdf"

  livecheck do
    url :url
    strategy :github_latest
  end

  depends_on arch: :arm64
  depends_on macos: :monterey

  app "treat_pdf.app"

  zap trash: [
    "~/Library/Caches/io.github.herneygarcia.treat_pdf",
    "~/Library/Logs/treat_pdf",
    "~/Library/Preferences/io.github.herneygarcia.treat_pdf.plist",
    "~/Library/WebKit/io.github.herneygarcia.treat_pdf",
  ]
end
"""

VERSION = re.compile(r"\d+\.\d+\.\d+")
SHA256 = re.compile(r"[0-9a-f]{64}")


def make_cask(version: str, sha256: str) -> str:
    """The cask text; raises ValueError naming the bad input."""
    if not VERSION.fullmatch(version):
        raise ValueError(f"version must be X.Y.Z (digits), got {version!r}")
    sha256 = sha256.lower()
    if not SHA256.fullmatch(sha256):
        raise ValueError(f"sha256 must be 64 hex characters, got {sha256!r}")
    return CASK.format(version=version, sha256=sha256)


def main(argv: list[str]) -> int:
    if len(argv) not in (2, 3):
        print(__doc__, file=sys.stderr)
        return 2
    try:
        cask = make_cask(argv[0], argv[1])
    except ValueError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    if len(argv) == 3:
        out = Path(argv[2])
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(cask, "utf-8")
    else:
        sys.stdout.write(cask)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
