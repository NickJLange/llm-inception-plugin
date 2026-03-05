"""
Live FIM integration test — skipped unless INCEPTION_API_KEY is set.
Run with: pytest -m live
"""
import pytest
from click.testing import CliRunner

from llm_inception import inception


@pytest.mark.live
def test_live_fim_returns_completion(live_key):
    """fim command must produce non-empty output against the real API."""
    runner = CliRunner()
    result = runner.invoke(
        inception,
        ["fim", "--prefix", "def add(a, b):\n    "],
        env={"INCEPTION_API_KEY": live_key},
        catch_exceptions=False,
    )
    assert result.exit_code == 0, f"fim failed: {result.output}"
    assert len(result.output.strip()) > 0
