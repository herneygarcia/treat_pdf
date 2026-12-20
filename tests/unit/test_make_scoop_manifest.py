import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "packaging" / "make_scoop_manifest.py"
SHA = "0123456789abcdef" * 4
URL = (
    "https://github.com/herneygarcia/treat_pdf/releases/download/v0.1.0/"
    "treat_pdf-0.1.0-windows-x64.exe#/treat_pdf.exe"
)


def run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args], capture_output=True, text=True, check=False
    )


def test_make_scoop_manifest_prints_filled_manifest() -> None:
    """windows_install scenario 1."""
    result = run("0.1.0", SHA)
    assert result.returncode == 0
    assert result.stdout.endswith("}\n")
    manifest = json.loads(result.stdout)
    assert manifest["version"] == "0.1.0"
    assert manifest["description"] == "Merge and split PDF files on your own computer"
    assert manifest["homepage"] == "https://github.com/herneygarcia/treat_pdf"
    assert manifest["architecture"] == {"64bit": {"url": URL, "hash": SHA}}
    assert manifest["shortcuts"] == [["treat_pdf.exe", "treat_pdf"]]


def test_make_scoop_manifest_writes_output_file(tmp_path: Path) -> None:
    """windows_install scenario 2."""
    out = tmp_path / "bucket" / "treat-pdf.json"
    assert run("0.1.0", SHA, str(out)).returncode == 0
    assert out.read_text("utf-8") == run("0.1.0", SHA).stdout


def test_make_scoop_manifest_upper_case_sha_is_lowered() -> None:
    """windows_install scenario 3."""
    manifest = json.loads(run("0.1.0", SHA.upper()).stdout)
    assert manifest["architecture"]["64bit"]["hash"] == SHA


@pytest.mark.parametrize("version", ["v0.1.0", "0.1", "abc"])
def test_make_scoop_manifest_bad_version_exits_1_writes_nothing(
    version: str, tmp_path: Path
) -> None:
    """windows_install scenario 4."""
    out = tmp_path / "treat-pdf.json"
    result = run(version, SHA, str(out))
    assert result.returncode == 1
    assert "version" in result.stderr
    assert not out.exists()


@pytest.mark.parametrize("sha", [SHA[:-1], "g" * 64])
def test_make_scoop_manifest_bad_sha_exits_1_writes_nothing(sha: str, tmp_path: Path) -> None:
    """windows_install scenario 5."""
    out = tmp_path / "treat-pdf.json"
    result = run("0.1.0", sha, str(out))
    assert result.returncode == 1
    assert "sha256" in result.stderr
    assert not out.exists()
