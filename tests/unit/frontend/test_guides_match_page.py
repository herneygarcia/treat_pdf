import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
FRONTEND = ROOT / "src" / "treat_pdf" / "frontend"

# The page's button and option names each guide must use, written in bold,
# exactly as the page shows them in that language.
GUIDES = {
    "en": (
        ROOT / "docs" / "USER_GUIDE.md",
        [
            "Merge PDFs",
            "Split PDF",
            "Download",
            "Page ranges",
            "Every page on its own",
            "Every N pages",
        ],
    ),
    "es": (
        ROOT / "docs" / "GUIA_DE_USUARIO.md",
        [
            "Unir PDF",
            "Dividir PDF",
            "Descargar",
            "Rangos de páginas",
            "Cada página por separado",
            "Cada N páginas",
        ],
    ),
}


def page_texts(lang: str) -> set[str]:
    data: dict[str, str] = json.loads((FRONTEND / "i18n" / f"{lang}.json").read_text("utf-8"))
    return set(data.values())


def headings(path: Path) -> list[str]:
    """Section numbers of the `## ` headings, e.g. ["1", "2", ...]."""
    return re.findall(r"^## (\d+)\.", path.read_text("utf-8"), flags=re.MULTILINE)


@pytest.mark.parametrize("lang", sorted(GUIDES))
def test_guide_names_are_bold_and_match_the_page(lang: str) -> None:
    """user_guides_web scenario 4."""
    path, names = GUIDES[lang]
    text = path.read_text("utf-8")
    texts = page_texts(lang)
    not_on_page = [name for name in names if name not in texts]
    not_in_guide = [name for name in names if f"**{name}**" not in text]
    assert not_on_page == []
    assert not_in_guide == []


def test_guides_have_the_same_sections() -> None:
    """user_guides_web scenario 5."""
    english, spanish = (headings(path) for path, _ in GUIDES.values())
    assert english
    assert english == spanish


def test_guides_no_longer_send_users_to_docs_first() -> None:
    """user_guides_web: section 1 opens the page at /, not /docs."""
    for path, _ in GUIDES.values():
        start = path.read_text("utf-8").split("\n## 2.")[0]
        assert "http://127.0.0.1:8000/>" in start
        assert "8000/docs" not in start
