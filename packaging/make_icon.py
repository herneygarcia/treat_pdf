"""Render packaging/icon.svg to packaging/icon.png (1024x1024, clear corners). macOS only.

Usage: uv run --group build python packaging/make_icon.py
Uses macOS's own SVG renderer (qlmanage), then Pillow to make the corners transparent.
"""

import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
SIZE, MARGIN, RADIUS = 1024, 100, 185  # must match the rounded square in icon.svg


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(
            ["qlmanage", "-t", "-s", str(SIZE), "-o", tmp, str(HERE / "icon.svg")],
            check=True,
            capture_output=True,
        )
        image = Image.open(Path(tmp) / "icon.svg.png").convert("RGBA")
    mask = Image.new("L", (SIZE, SIZE), 0)
    box = (MARGIN, MARGIN, SIZE - MARGIN - 1, SIZE - MARGIN - 1)
    ImageDraw.Draw(mask).rounded_rectangle(box, radius=RADIUS, fill=255)
    image.putalpha(mask)
    image.save(HERE / "icon.png")
    print(f"Wrote {HERE / 'icon.png'}")


if __name__ == "__main__":
    main()
