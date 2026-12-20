from pathlib import Path

import pytest

DOCS = Path(__file__).resolve().parents[2] / "docs"

# guide file, its section 1 heading, its /docs section heading, its "from source only" note
GUIDES = {
    "en": (
        DOCS / "USER_GUIDE.md",
        "## 1. Install and open the app",
        "## 7. Other way: the `/docs` form (optional)",
        "only when you run it from the source code",
    ),
    "es": (
        DOCS / "GUIA_DE_USUARIO.md",
        "## 1. Instalar y abrir la aplicación",
        "## 7. Otra forma: el formulario `/docs` (opcional)",
        "solo si la ejecutas desde el código fuente",
    ),
}
SECTION_1_REQUIRED = [
    "brew install --cask herneygarcia/tap/treat-pdf",
    "scoop install herneygarcia/treat-pdf",
    "Open Anyway",
    "Run anyway",
    "../README.md#install",
    "uv sync",
    "uv run uvicorn treat_pdf.api.app:app",
    "http://127.0.0.1:8000/",
]


def section(text: str, heading: str) -> str:
    start = text.index(heading + "\n")
    end = text.find("\n## ", start + 1)
    return text[start : end if end != -1 else None]


@pytest.mark.parametrize("lang", GUIDES)
def test_guide_section_1_covers_app_and_source(lang: str) -> None:
    """readme_download scenario 4."""
    path, heading, _, _ = GUIDES[lang]
    part = section(path.read_text("utf-8"), heading)
    assert [item for item in SECTION_1_REQUIRED if item not in part] == []


@pytest.mark.parametrize("lang", GUIDES)
def test_guide_docs_form_only_from_source(lang: str) -> None:
    """readme_download scenario 5."""
    path, _, heading, note = GUIDES[lang]
    assert note in section(path.read_text("utf-8"), heading)
