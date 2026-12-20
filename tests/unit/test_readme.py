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
