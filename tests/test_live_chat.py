"""
Live integration tests — skipped unless INCEPTION_API_KEY is set.
Run with: pytest -m live
"""
import pytest

from llm_inception import INCEPTION_API_BASE, InceptionChat


@pytest.mark.live
def test_live_mercury2_chat(live_key):
    """mercury-2 must return a non-empty response for a simple prompt."""
    model = InceptionChat(
        model_id="mercury-2", model_name="mercury-2", api_base=INCEPTION_API_BASE
    )
    model.key = live_key
    response = model.prompt("Say hi in one word.")
    text = response.text()
    assert isinstance(text, str)
    assert len(text.strip()) > 0


@pytest.mark.live
def test_live_mercury_coder_small_chat(live_key):
    """mercury-coder-small must return a non-empty response."""
    model = InceptionChat(
        model_id="mercury-coder-small",
        model_name="mercury-coder-small",
        api_base=INCEPTION_API_BASE,
    )
    model.key = live_key
    response = model.prompt("Print hello world in Python.")
    text = response.text()
    assert isinstance(text, str)
    assert len(text.strip()) > 0
