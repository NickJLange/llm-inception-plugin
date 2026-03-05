import json
import os

import pytest

INCEPTION_API_BASE = "https://api.inceptionlabs.ai/v1"
TEST_KEY = "test-inception-key-abc123"


# ---------------------------------------------------------------------------
# SSE helpers
# ---------------------------------------------------------------------------


def sse_chunk(content: str) -> bytes:
    """Build a single SSE data line for a chat completion streaming chunk."""
    payload = {
        "choices": [{"delta": {"content": content}, "finish_reason": None}],
        "usage": None,
    }
    return f"data: {json.dumps(payload)}\n\n".encode()


def sse_done() -> bytes:
    return b"data: [DONE]\n\n"


def sse_response(tokens: list[str]) -> bytes:
    """Build a complete SSE stream from a list of token strings."""
    parts = [sse_chunk(t) for t in tokens] + [sse_done()]
    return b"".join(parts)


def fim_sse_chunk(text: str) -> bytes:
    """Build a single SSE data line for a FIM completions chunk."""
    payload = {"choices": [{"text": text, "finish_reason": None}]}
    return f"data: {json.dumps(payload)}\n\n".encode()


def fim_sse_response(tokens: list[str]) -> bytes:
    """Build a complete SSE stream for FIM completions."""
    parts = [fim_sse_chunk(t) for t in tokens] + [sse_done()]
    return b"".join(parts)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def mock_key(monkeypatch):
    """Inject a fake INCEPTION_API_KEY and bypass the llm keystore."""
    monkeypatch.setenv("INCEPTION_API_KEY", TEST_KEY)
    monkeypatch.setattr("llm.load_keys", lambda: {})
    return TEST_KEY


@pytest.fixture()
def live_key():
    """Return the real INCEPTION_API_KEY or skip the test."""
    key = os.environ.get("INCEPTION_API_KEY")
    if not key:
        pytest.skip("INCEPTION_API_KEY not set — skipping live test")
    return key


# ---------------------------------------------------------------------------
# Custom pytest mark
# ---------------------------------------------------------------------------


def pytest_configure(config):
    config.addinivalue_line(
        "markers", "live: requires a real INCEPTION_API_KEY to be set"
    )
