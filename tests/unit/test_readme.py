import sys
from pathlib import Path

README = Path(__file__).resolve().parents[2] / "README.md"

REQUIRED = [
    "git clone https://github.com/herneygarcia/treat_pdf.git",
    "uv sync",
    "uv run uvicorn treat_pdf.api.app:app",
    "http://127.0.0.1:8000/",
    "Ctrl + C",
]
OUTDATED = ["specification phase", "Planned features"]


def test_readme_explains_how_to_run_locally() -> None:
    """readme_local scenario 1."""
    text = README.read_text("utf-8")
    assert [step for step in REQUIRED if step not in text] == []


def test_readme_has_no_outdated_status() -> None:
    """readme_local scenario 1."""
    text = README.read_text("utf-8")
    assert [phrase for phrase in OUTDATED if phrase in text] == []


def section(text: str, heading: str) -> str:
    """The text of the `## heading` section, up to the next `## `."""
    start = text.index(f"\n## {heading}\n")
    end = text.find("\n## ", start + 1)
    return text[start : end if end != -1 else None]


INSTALL_REQUIRED = [
    "brew install --cask herneygarcia/tap/treat-pdf",
    "scoop bucket add herneygarcia https://github.com/herneygarcia/scoop-bucket",
    "scoop install herneygarcia/treat-pdf",
    "https://github.com/herneygarcia/treat_pdf/releases/latest",
    "Open Anyway",
    "More info",
    "Run anyway",
    "~/Library/Logs/treat_pdf/treat_pdf.log",
    r"%LOCALAPPDATA%\treat_pdf\Logs\treat_pdf.log",
]


def test_readme_install_section_comes_first_with_every_way() -> None:
    """readme_download scenario 1."""
    text = README.read_text("utf-8")
    assert text.index("\n## Install\n") < text.index("\n## Run it from the source code\n")
    install = section(text, "Install")
    assert [item for item in INSTALL_REQUIRED if item not in install] == []


def test_readme_commands_match_packaging() -> None:
    """readme_download scenario 2."""
    sys.path.insert(0, str(README.parent / "packaging"))
    from make_cask import CASK
    from update_bucket import BUCKET_REPO
    from update_tap import TAP_REPO

    owner, repo = TAP_REPO.split("/")
    tap = f"{owner}/{repo.removeprefix('homebrew-')}"
    token = CASK.split('"')[1]
    install = section(README.read_text("utf-8"), "Install")
    assert f"brew install --cask {tap}/{token}" in install
    assert f"scoop bucket add {owner} https://github.com/{BUCKET_REPO}" in install
    assert f"scoop install {owner}/{token}" in install
