## Why

The `llm` CLI has no native support for Inception Labs' Mercury models — the first commercial-scale diffusion LLMs. Mercury offers a qualitatively different inference paradigm (parallel token refinement rather than sequential generation) that produces throughput up to ~1,000 tokens/sec with distinct user-visible behaviour (the `diffusing` streaming mode). Exposing these models through `llm` lets users access them with the same interface they already use for every other provider.

## What Changes

- New Python package `llm-inception` published to PyPI, installable via `llm install llm-inception`
- Registers two Inception models into `llm`'s model registry: `mercury-2` and `mercury-coder-small`
- Adds a `diffusing` prompt option unique to Mercury that streams intermediate noisy tokens as they are refined, making the diffusion process visible
- Adds a `llm inception fim` CLI subcommand for fill-in-the-middle code completions (Mercury Coder's `/v1/fim/completions` endpoint)
- API key stored under the name `inception`; readable from the `INCEPTION_API_KEY` environment variable

## Capabilities

### New Capabilities

- `model-registration`: Register `mercury-2` and `mercury-coder-small` as first-class `llm` models backed by `https://api.inceptionlabs.ai/v1`, covering API key resolution, conversation history, streaming, and token-usage reporting
- `diffusing-option`: Expose the Mercury-specific `diffusing` boolean prompt option that, when enabled, streams intermediate noisy tokens through the standard `llm` streaming interface
- `fim-command`: Provide an `llm inception fim` CLI command that accepts `--prefix` / `--suffix` arguments and calls `/v1/fim/completions` to perform fill-in-the-middle code completion

### Modified Capabilities

_(none — this is a new package with no existing specs)_

## Impact

- **New files**: `llm_inception.py`, `pyproject.toml`, `README.md`, `tests/`
- **Dependencies added**: `llm >= 0.17`, `httpx` (already a transitive dep of `llm`)
- **External API**: `https://api.inceptionlabs.ai/v1` — requires a valid `INCEPTION_API_KEY`
- **No breaking changes** to any existing `llm` behaviour; the plugin is opt-in via install
