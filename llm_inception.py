import json
import sys
from typing import Optional

import click
import httpx
import llm
from llm.default_plugins.openai_models import AsyncChat, Chat
from pydantic import Field

INCEPTION_API_BASE = "https://api.inceptionlabs.ai/v1"

# Known Mercury models.
MODELS = [
    {"model_id": "mercury-2", "model_name": "mercury-2"},
    {"model_id": "mercury-coder-small", "model_name": "mercury-coder-small"},
]


class _InceptionMixin:
    """Shared behaviour for Inception sync and async chat models."""

    needs_key = "inception"
    key_env_var = "INCEPTION_API_KEY"

    class Options(Chat.Options):
        diffusing: Optional[bool] = Field(
            description=(
                "Stream intermediate diffusion token states. When enabled, "
                "Mercury streams noisy token states as they are refined, "
                "making the diffusion process visible in real time."
            ),
            default=None,
        )

    def build_kwargs(self, prompt, stream):
        kwargs = super().build_kwargs(prompt, stream)
        # `diffusing` lands in kwargs via not_nulls(prompt.options); pop it
        # and forward as a Mercury-specific extra_body param instead.
        diffusing = kwargs.pop("diffusing", None)
        if diffusing:
            kwargs["extra_body"] = {**kwargs.get("extra_body", {}), "diffusing": True}
        return kwargs

    def __str__(self) -> str:
        return f"Inception: {self.model_id}"


class InceptionChat(_InceptionMixin, Chat):
    pass


class InceptionAsyncChat(_InceptionMixin, AsyncChat):
    pass


@llm.hookimpl
def register_models(register):
    for spec in MODELS:
        kwargs = dict(
            model_id=spec["model_id"],
            model_name=spec["model_name"],
            api_base=INCEPTION_API_BASE,
        )
        register(
            InceptionChat(**kwargs),
            InceptionAsyncChat(**kwargs),
        )


# ---------------------------------------------------------------------------
# CLI commands
# ---------------------------------------------------------------------------


@click.group()
def inception():
    """Commands for the llm-inception plugin."""


@inception.command(name="fim")
@click.option("--prefix", required=True, help="Code before the cursor.")
@click.option(
    "--suffix",
    default="",
    show_default=True,
    help="Code after the cursor. Defaults to empty string.",
)
@click.option(
    "-m",
    "--model",
    default="mercury-coder-small",
    show_default=True,
    help="Model to use for fill-in-the-middle completion.",
)
def fim_command(prefix, suffix, model):
    """Fill-in-the-middle code completion via the Inception API."""
    key = llm.get_key(alias="inception", env="INCEPTION_API_KEY")
    if not key:
        raise click.ClickException(
            "No 'inception' API key found. "
            "Set it with:  llm keys set inception\n"
            "Or export:    INCEPTION_API_KEY=<your-key>"
        )

    url = f"{INCEPTION_API_BASE}/fim/completions"
    headers = {
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "prompt": prefix,
        "suffix": suffix,
        "stream": True,
    }

    try:
        with httpx.stream("POST", url, json=payload, headers=headers, timeout=60) as resp:
            if resp.status_code >= 400:
                body = resp.read().decode()
                click.echo(f"Error {resp.status_code}: {body}", err=True)
                sys.exit(1)
            for line in resp.iter_lines():
                if not line.startswith("data: "):
                    continue
                data = line[len("data: "):]
                if data == "[DONE]":
                    break
                try:
                    chunk = json.loads(data)
                    text = (chunk.get("choices") or [{}])[0].get("text", "")
                    if text:
                        click.echo(text, nl=False)
                except json.JSONDecodeError:
                    pass
    except httpx.HTTPError as exc:
        click.echo(f"HTTP error: {exc}", err=True)
        sys.exit(1)

    click.echo("")  # final newline


@llm.hookimpl
def register_commands(cli):
    cli.add_command(inception)
