import sys
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "packaging"))

from update_tap import ReleaseError, asset_sha, sha_from_release  # noqa: E402

SHA = "7e42ab8134223d98ae37ebbd949deca9c98da9037f75eb185b48a364eb53f2d9"


def release(**changes: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "tag_name": "v0.1.0",
        "draft": False,
        "prerelease": False,
        "assets": [
            {"name": "treat_pdf-0.1.0-windows-x64.exe", "digest": "sha256:" + "0" * 64},
            {"name": "treat_pdf-0.1.0-macos-arm64.zip", "digest": f"sha256:{SHA}"},
        ],
    }
    data.update(changes)
    return data


def test_sha_from_release_returns_macos_zip_digest() -> None:
    """homebrew_tap scenario 6."""
    assert sha_from_release(release(), "0.1.0") == SHA


@pytest.mark.parametrize("kind", ["draft", "prerelease"])
def test_sha_from_release_unpublished_raises_naming_it(kind: str) -> None:
    """homebrew_tap scenario 7."""
    with pytest.raises(ReleaseError, match=kind.replace("prerelease", "pre-release")):
        sha_from_release(release(**{kind: True}), "0.1.0")


def test_sha_from_release_without_macos_zip_raises_naming_file() -> None:
    """homebrew_tap scenario 8."""
    data = release(assets=[release()["assets"][0]])
    with pytest.raises(ReleaseError, match="treat_pdf-0.1.0-macos-arm64.zip"):
        sha_from_release(data, "0.1.0")


def test_sha_from_release_zip_without_digest_raises_naming_file() -> None:
    """homebrew_tap scenario 8."""
    data = release(assets=[{"name": "treat_pdf-0.1.0-macos-arm64.zip", "digest": None}])
    with pytest.raises(ReleaseError, match="treat_pdf-0.1.0-macos-arm64.zip"):
        sha_from_release(data, "0.1.0")


EXE = "treat_pdf-0.1.0-windows-x64.exe"


def test_asset_sha_returns_named_file_digest() -> None:
    """windows_install scenario 6."""
    assert asset_sha(release(), EXE) == "0" * 64


@pytest.mark.parametrize("kind", ["draft", "prerelease"])
def test_asset_sha_unpublished_raises_naming_it(kind: str) -> None:
    """windows_install scenario 6."""
    with pytest.raises(ReleaseError, match=kind.replace("prerelease", "pre-release")):
        asset_sha(release(**{kind: True}), EXE)


def test_asset_sha_missing_file_or_digest_raises_naming_file() -> None:
    """windows_install scenario 6."""
    with pytest.raises(ReleaseError, match=EXE):
        asset_sha(release(assets=[]), EXE)
    with pytest.raises(ReleaseError, match=EXE):
        asset_sha(release(assets=[{"name": EXE, "digest": None}]), EXE)
