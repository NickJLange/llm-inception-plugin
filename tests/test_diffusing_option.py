"""
Tests for the diffusing-option capability.
Covers: option availability, default-off, extra_body injection,
no clobbering of other extra_body keys, streaming compatibility.
"""
import json

import httpx
import pytest
import respx
from pydantic import ValidationError

from llm_inception import INCEPTION_API_BASE, InceptionChat
from tests.conftest import TEST_KEY, sse_response


def _make_model():
    return InceptionChat(
        model_id="mercury-2", model_name="mercury-2", api_base=INCEPTION_API_BASE
    )


# ---------------------------------------------------------------------------
# Unit tests — Options validation
# ---------------------------------------------------------------------------


def test_diffusing_default_is_none():
    model = _make_model()
    opts = model.Options()
    assert opts.diffusing is None


def test_diffusing_accepts_true():
    model = _make_model()
    opts = model.Options(diffusing=True)
    assert opts.diffusing is True


def test_diffusing_accepts_false():
    model = _make_model()
    opts = model.Options(diffusing=False)
    assert opts.diffusing is False


def test_diffusing_rejects_invalid_string():
    model = _make_model()
    with pytest.raises((ValidationError, ValueError)):
        model.Options(diffusing="maybe")


# ---------------------------------------------------------------------------
# Unit tests — build_kwargs
# ---------------------------------------------------------------------------


def _build_kwargs_with_diffusing(diffusing_value):
    """Helper: build kwargs for a prompt with the given diffusing option."""
    model = _make_model()
    opts = model.Options(diffusing=diffusing_value)

    # Minimal prompt stub — only fields that build_kwargs inspects
    class _Prompt:
        options = opts
        schema = None
        tools: list = []

    return model.build_kwargs(_Prompt(), stream=False)


def test_build_kwargs_no_diffusing_by_default():
    """When diffusing is None, the key must not appear in kwargs or extra_body."""
    kwargs = _build_kwargs_with_diffusing(None)
    assert "diffusing" not in kwargs
    assert "diffusing" not in kwargs.get("extra_body", {})


def test_build_kwargs_diffusing_false_not_injected():
    """When diffusing is False, it must not be sent to the API."""
    kwargs = _build_kwargs_with_diffusing(False)
    assert "diffusing" not in kwargs
    assert "diffusing" not in kwargs.get("extra_body", {})


def test_build_kwargs_diffusing_true_injected():
    """When diffusing is True, extra_body must contain diffusing=True."""
    kwargs = _build_kwargs_with_diffusing(True)
    assert "diffusing" not in kwargs  # must not remain as a top-level kwarg
    assert kwargs.get("extra_body", {}).get("diffusing") is True


def test_build_kwargs_diffusing_does_not_clobber_extra_body(monkeypatch):
    """diffusing must be merged into extra_body, not replace pre-existing keys."""
    from llm.default_plugins.openai_models import Chat

    original = Chat.build_kwargs

    def _with_pre_existing(self, prompt, stream):
        kw = original(self, prompt, stream)
        kw.setdefault("extra_body", {})["pre_existing"] = "yes"
        return kw

    monkeypatch.setattr(Chat, "build_kwargs", _with_pre_existing)

    kwargs = _build_kwargs_with_diffusing(True)
    assert kwargs["extra_body"]["diffusing"] is True
    assert kwargs["extra_body"]["pre_existing"] == "yes"


# ---------------------------------------------------------------------------
# Mocked HTTP tests
# ---------------------------------------------------------------------------


@respx.mock
def test_diffusing_present_in_request_body(mock_key):
    """With diffusing=True, the API request body must contain 'diffusing': true."""
    url = f"{INCEPTION_API_BASE}/chat/completions"
    respx.post(url).mock(
        return_value=httpx.Response(
            200,
            content=sse_response(["hi"]),
            headers={"content-type": "text/event-stream"},
        )
    )

    model = _make_model()
    # Options are passed as keyword args directly to model.prompt() in llm 0.28
    response = model.prompt("hello", diffusing=True)
    response.text()

    body = json.loads(respx.calls.last.request.content)
    assert body.get("diffusing") is True


@respx.mock
def test_diffusing_absent_from_request_by_default(mock_key):
    """Without diffusing option, 'diffusing' must not appear in the request body."""
    url = f"{INCEPTION_API_BASE}/chat/completions"
    respx.post(url).mock(
        return_value=httpx.Response(
            200,
            content=sse_response(["hi"]),
            headers={"content-type": "text/event-stream"},
        )
    )

    model = _make_model()
    response = model.prompt("hello")
    response.text()

    body = json.loads(respx.calls.last.request.content)
    assert "diffusing" not in body
