"""
Tests for the fim-command capability.
Covers: command registration, --prefix/--suffix args, -m option,
correct API endpoint + body + auth, stdout output, error handling.
"""
import json

import httpx
import respx
from click.testing import CliRunner

from llm_inception import inception
from tests.conftest import INCEPTION_API_BASE, TEST_KEY, fim_sse_response


FIM_URL = f"{INCEPTION_API_BASE}/fim/completions"


def _run(*args, env=None):
    """Invoke the inception group with the CliRunner."""
    runner = CliRunner()
    return runner.invoke(inception, list(args), env=env, catch_exceptions=False)


def _key_env():
    return {"INCEPTION_API_KEY": TEST_KEY}


# ---------------------------------------------------------------------------
# Command structure
# ---------------------------------------------------------------------------


def test_inception_group_has_fim():
    result = _run("--help")
    assert "fim" in result.output


def test_fim_help_shows_options():
    result = _run("fim", "--help")
    assert "--prefix" in result.output
    assert "--suffix" in result.output
    # -m / --model both appear; check at least one
    assert "--model" in result.output or "-m" in result.output


# ---------------------------------------------------------------------------
# Argument validation
# ---------------------------------------------------------------------------


def test_fim_requires_prefix():
    runner = CliRunner()
    result = runner.invoke(
        inception, ["fim", "--suffix", "x"], env=_key_env(), catch_exceptions=False
    )
    assert result.exit_code != 0


# ---------------------------------------------------------------------------
# Mocked HTTP tests
# ---------------------------------------------------------------------------


@respx.mock
def test_fim_correct_endpoint_and_body():
    """fim must POST to /fim/completions with model, prompt, and suffix."""
    route = respx.post(FIM_URL).mock(
        return_value=httpx.Response(
            200,
            content=fim_sse_response([" 2"]),
            headers={"content-type": "text/event-stream"},
        )
    )

    result = _run("fim", "--prefix", "x =", "--suffix", "1", env=_key_env())

    assert result.exit_code == 0
    assert route.called

    body = json.loads(route.calls.last.request.content)
    assert body["model"] == "mercury-coder-small"
    assert body["prompt"] == "x ="
    assert body["suffix"] == "1"


@respx.mock
def test_fim_authorization_header(mock_key):
    """fim must include Authorization: Bearer <key> in the request."""
    respx.post(FIM_URL).mock(
        return_value=httpx.Response(
            200,
            content=fim_sse_response(["ok"]),
            headers={"content-type": "text/event-stream"},
        )
    )

    _run("fim", "--prefix", "x", env=_key_env())

    assert respx.calls.last.request.headers["authorization"] == f"Bearer {TEST_KEY}"


@respx.mock
def test_fim_output_written_to_stdout():
    """fim must write completion text to stdout."""
    respx.post(FIM_URL).mock(
        return_value=httpx.Response(
            200,
            content=fim_sse_response(["    ", "return", " x + y"]),
            headers={"content-type": "text/event-stream"},
        )
    )

    result = _run("fim", "--prefix", "def add(x, y):", env=_key_env())

    assert result.exit_code == 0
    assert "return x + y" in result.output


@respx.mock
def test_fim_default_model_is_mercury_coder_small():
    """fim without -m must use mercury-coder-small."""
    route = respx.post(FIM_URL).mock(
        return_value=httpx.Response(
            200,
            content=fim_sse_response(["ok"]),
            headers={"content-type": "text/event-stream"},
        )
    )

    _run("fim", "--prefix", "x =", env=_key_env())

    body = json.loads(route.calls.last.request.content)
    assert body["model"] == "mercury-coder-small"


@respx.mock
def test_fim_custom_model_sent_in_body():
    """fim with -m mercury-2 must set model to mercury-2 in the request."""
    route = respx.post(FIM_URL).mock(
        return_value=httpx.Response(
            200,
            content=fim_sse_response(["ok"]),
            headers={"content-type": "text/event-stream"},
        )
    )

    _run("fim", "--prefix", "x =", "-m", "mercury-2", env=_key_env())

    body = json.loads(route.calls.last.request.content)
    assert body["model"] == "mercury-2"


@respx.mock
def test_fim_empty_suffix_by_default():
    """fim without --suffix must send suffix as empty string."""
    route = respx.post(FIM_URL).mock(
        return_value=httpx.Response(
            200,
            content=fim_sse_response(["ok"]),
            headers={"content-type": "text/event-stream"},
        )
    )

    _run("fim", "--prefix", "x =", env=_key_env())

    body = json.loads(route.calls.last.request.content)
    assert body["suffix"] == ""


def test_fim_missing_key_exits_nonzero(monkeypatch):
    """fim without an API key must exit with non-zero status."""
    monkeypatch.setattr("llm.load_keys", lambda: {})
    runner = CliRunner()
    result = runner.invoke(
        inception,
        ["fim", "--prefix", "x ="],
        env={"INCEPTION_API_KEY": ""},
        catch_exceptions=False,
    )
    assert result.exit_code != 0
    assert "inception" in result.output.lower()


@respx.mock
def test_fim_api_error_exits_nonzero():
    """fim must exit non-zero on a 4xx API response."""
    respx.post(FIM_URL).mock(
        return_value=httpx.Response(400, json={"error": "bad request"})
    )

    runner = CliRunner()
    result = runner.invoke(
        inception,
        ["fim", "--prefix", "x ="],
        env=_key_env(),
        catch_exceptions=True,
    )
    assert result.exit_code != 0
