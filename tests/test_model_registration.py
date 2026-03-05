"""
Tests for model-registration capability.
Covers: plugin load, model IDs, key attributes, API request shape,
streaming, non-streaming, conversation history, token usage.
"""
import json

import httpx
import respx

from llm_inception import INCEPTION_API_BASE, MODELS, InceptionAsyncChat, InceptionChat, register_models
from tests.conftest import TEST_KEY, sse_response


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _collect_models():
    """Call register_models and return all registered model instances."""
    registered = []

    def _register(*models):
        registered.extend(models)

    register_models(_register)
    return registered


def _make_model(model_id="mercury-2"):
    return InceptionChat(
        model_id=model_id, model_name=model_id, api_base=INCEPTION_API_BASE
    )


# ---------------------------------------------------------------------------
# Unit tests — no HTTP
# ---------------------------------------------------------------------------


def test_register_models_ids():
    """Both expected model IDs must be registered."""
    ids = [m.model_id for m in _collect_models()]
    assert "mercury-2" in ids
    assert "mercury-coder-small" in ids


def test_register_models_key_attrs():
    """Every registered model must use the inception key."""
    for model in _collect_models():
        assert model.needs_key == "inception"
        assert model.key_env_var == "INCEPTION_API_KEY"


def test_register_models_types():
    """Sync and async variants must both be registered for each model."""
    all_models = _collect_models()
    chat_models = [m for m in all_models if isinstance(m, InceptionChat)]
    async_models = [m for m in all_models if isinstance(m, InceptionAsyncChat)]
    assert len(chat_models) == len(MODELS)
    assert len(async_models) == len(MODELS)


def test_register_models_api_base():
    """Every registered model must point at the Inception API base."""
    for model in _collect_models():
        assert model.api_base == INCEPTION_API_BASE


def test_plugin_loads_without_key(monkeypatch):
    """Plugin must not raise on load even when no key is set."""
    import importlib

    import llm_inception

    monkeypatch.setattr("llm.load_keys", lambda: {})
    monkeypatch.delenv("INCEPTION_API_KEY", raising=False)
    importlib.reload(llm_inception)  # should not raise
    models = _collect_models()
    assert len(models) == len(MODELS) * 2  # sync + async


# ---------------------------------------------------------------------------
# Mocked HTTP tests
# ---------------------------------------------------------------------------


@respx.mock
def test_streaming_request_body_and_auth(mock_key):
    """Streaming request must send correct body and Authorization header."""
    url = f"{INCEPTION_API_BASE}/chat/completions"
    respx.post(url).mock(
        return_value=httpx.Response(
            200,
            content=sse_response(["Hello", ", ", "world"]),
            headers={"content-type": "text/event-stream"},
        )
    )

    model = _make_model()
    response = model.prompt("hi")
    text = response.text()

    assert text == "Hello, world"

    request = respx.calls.last.request
    body = json.loads(request.content)
    assert body["model"] == "mercury-2"
    assert body["messages"] == [{"role": "user", "content": "hi"}]
    assert request.headers["authorization"] == f"Bearer {TEST_KEY}"


@respx.mock
def test_non_streaming_request(mock_key):
    """Non-streaming request must return the full response text."""
    url = f"{INCEPTION_API_BASE}/chat/completions"
    payload = {
        "choices": [
            {"message": {"content": "42", "tool_calls": None}, "finish_reason": "stop"}
        ],
        "usage": {"prompt_tokens": 5, "completion_tokens": 1, "total_tokens": 6},
    }
    respx.post(url).mock(return_value=httpx.Response(200, json=payload))

    model = _make_model()
    response = model.prompt("what is 6*7?", stream=False)
    assert response.text() == "42"


@respx.mock
def test_token_usage_reported(mock_key):
    """Token usage from the API response must be stored on the response object."""
    url = f"{INCEPTION_API_BASE}/chat/completions"
    payload = {
        "choices": [
            {"message": {"content": "hi", "tool_calls": None}, "finish_reason": "stop"}
        ],
        "usage": {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30},
    }
    respx.post(url).mock(return_value=httpx.Response(200, json=payload))

    model = _make_model()
    response = model.prompt("hello", stream=False)
    response.text()  # trigger completion
    assert response.input_tokens == 10
    assert response.output_tokens == 20


@respx.mock
def test_correct_api_base_url(mock_key):
    """Requests must go to the Inception API host, not OpenAI."""
    route = respx.post(f"{INCEPTION_API_BASE}/chat/completions").mock(
        return_value=httpx.Response(
            200,
            content=sse_response(["ok"]),
            headers={"content-type": "text/event-stream"},
        )
    )
    model = _make_model()
    model.prompt("test").text()
    assert route.called
    assert "api.inceptionlabs.ai" in str(respx.calls.last.request.url)
