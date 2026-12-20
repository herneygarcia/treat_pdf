from typer.testing import CliRunner

from treat_pdf.cli.main import app


def test_cli_help_lists_merge_and_split() -> None:
    """Scenario 17."""
    result = CliRunner().invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "merge" in result.stdout
    assert "split" in result.stdout
