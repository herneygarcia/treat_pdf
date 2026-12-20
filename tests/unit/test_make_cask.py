import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "packaging" / "make_cask.py"
SHA = "0123456789abcdef" * 4
ZAP_PATHS = [
    "~/Library/Caches/io.github.herneygarcia.treat_pdf",
    "~/Library/Logs/treat_pdf",
    "~/Library/Preferences/io.github.herneygarcia.treat_pdf.plist",
    "~/Library/WebKit/io.github.herneygarcia.treat_pdf",
]


def run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args], capture_output=True, text=True, check=False
    )


def test_make_cask_prints_filled_cask() -> None:
    """homebrew_tap scenario 1."""
    result = run("0.1.0", SHA)
    assert result.returncode == 0
    cask = result.stdout
    assert cask.startswith('cask "treat-pdf" do\n')
    assert 'version "0.1.0"' in cask
    assert f'sha256 "{SHA}"' in cask
    assert (
        'url "https://github.com/herneygarcia/treat_pdf/releases/download/'
        'v#{version}/treat_pdf-#{version}-macos-arm64.zip"'
    ) in cask
    assert 'app "treat_pdf.app"' in cask
    assert "depends_on arch: :arm64" in cask
    for path in ZAP_PATHS:
        assert f'"{path}"' in cask


def test_make_cask_writes_output_file(tmp_path: Path) -> None:
    """homebrew_tap scenario 2."""
    out = tmp_path / "Casks" / "treat-pdf.rb"
    result = run("0.1.0", SHA, str(out))
    assert result.returncode == 0
    assert out.read_text("utf-8") == run("0.1.0", SHA).stdout


def test_make_cask_upper_case_sha_is_lowered() -> None:
    """homebrew_tap scenario 3."""
    assert f'sha256 "{SHA}"' in run("0.1.0", SHA.upper()).stdout


@pytest.mark.parametrize("version", ["v0.1.0", "0.1", "abc", "0.1.0-rc1"])
def test_make_cask_bad_version_exits_1_writes_nothing(version: str, tmp_path: Path) -> None:
    """homebrew_tap scenario 4."""
    out = tmp_path / "treat-pdf.rb"
    result = run(version, SHA, str(out))
    assert result.returncode == 1
    assert "version" in result.stderr
    assert not out.exists()


@pytest.mark.parametrize("sha", [SHA[:-1], "g" * 64, ""])
def test_make_cask_bad_sha_exits_1_writes_nothing(sha: str, tmp_path: Path) -> None:
    """homebrew_tap scenario 5."""
    out = tmp_path / "treat-pdf.rb"
    result = run("0.1.0", sha, str(out))
    assert result.returncode == 1
    assert "sha256" in result.stderr
    assert not out.exists()
