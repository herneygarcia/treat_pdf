import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "packaging" / "check_version.py"


def run(tag: str, pyproject: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), tag, str(pyproject)],
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.fixture
def pyproject(tmp_path: Path) -> Path:
    path = tmp_path / "pyproject.toml"
    path.write_text('[project]\nname = "treat-pdf"\nversion = "0.1.0"\n', "utf-8")
    return path


def test_check_version_matching_tag_exits_0(pyproject: Path) -> None:
    """desktop_build scenario 8."""
    assert run("v0.1.0", pyproject).returncode == 0


def test_check_version_other_version_exits_1_naming_both(pyproject: Path) -> None:
    """desktop_build scenario 8."""
    result = run("v0.2.0", pyproject)
    assert result.returncode == 1
    assert "v0.2.0" in result.stderr
    assert "0.1.0" in result.stderr


def test_check_version_tag_without_v_exits_1(pyproject: Path) -> None:
    """desktop_build scenario 8."""
    assert run("0.1.0", pyproject).returncode == 1
