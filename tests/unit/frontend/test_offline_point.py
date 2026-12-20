import json
import re
from pathlib import Path

import pytest

FRONTEND = Path(__file__).resolve().parents[3] / "src" / "treat_pdf" / "frontend"
TEXTS = {
    "en": ("Works offline", "No internet needed: everything happens on this computer."),
    "es": ("Funciona sin internet", "No necesita conexión: todo pasa en este computador."),
}
ALLOWED_URLS = {"http://www.w3.org/2000/svg"}


@pytest.mark.parametrize("lang", TEXTS)
def test_offline_point_texts_replace_install_point(lang: str) -> None:
    """page_copy_desktop scenario 1."""
    texts = json.loads((FRONTEND / "i18n" / f"{lang}.json").read_text("utf-8"))
    assert (texts.get("point_offline"), texts.get("point_offline_sub")) == TEXTS[lang]
    assert not [key for key in texts if key.startswith("point_install")]


def test_offline_point_in_page_with_english_defaults() -> None:
    """page_copy_desktop scenario 2."""
    html = (FRONTEND / "index.html").read_text("utf-8")
    title, line = TEXTS["en"]
    assert f'data-i18n="point_offline">{title}<' in html
    assert f'data-i18n="point_offline_sub">{line}<' in html
    assert "your browser" not in html
    assert "Nothing to install" not in html


def test_page_loads_nothing_from_the_internet() -> None:
    """page_copy_desktop scenario 3: keeps "Works offline" true."""
    found = {
        f"{path.relative_to(FRONTEND)}: {url}"
        for path in FRONTEND.rglob("*")
        if path.suffix in {".html", ".css", ".js", ".json", ".svg"}
        for url in re.findall(r"https?://[^\s\"'()<>]+", path.read_text("utf-8"))
        if url not in ALLOWED_URLS and not re.match(r"https?://127\.0\.0\.1[:/]", url)
    }
    assert found == set()
