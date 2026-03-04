# llm-inception

[![PyPI](https://img.shields.io/pypi/v/llm-inception.svg)](https://pypi.org/project/llm-inception/)
[![Changelog](https://img.shields.io/github/v/release/njl/llm-inception?include_prereleases&label=changelog)](https://github.com/njl/llm-inception/releases)
[![Tests](https://github.com/njl/llm-inception/actions/workflows/test.yml/badge.svg)](https://github.com/njl/llm-inception/actions/workflows/test.yml)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](https://github.com/njl/llm-inception/blob/main/LICENSE)

[LLM](https://llm.datasette.io/) plugin providing access to [Inception Labs](https://www.inceptionlabs.ai/) Mercury diffusion models.

## Installation

Install this plugin in the same environment as LLM:
```bash
llm install llm-inception
```

## Usage

First, obtain an API key from [Inception Labs](https://www.inceptionlabs.ai/).

Configure the key using the `llm keys set inception` command:
```bash
llm keys set inception
```
```
<paste key here>
```

You can now access the Mercury models. Run `llm models` for a list.

To run a prompt through `mercury-2`:

```bash
llm -m mercury-2 'A sassy name for a pet sasquatch'
```

To start an interactive chat session:
```bash
llm chat -m mercury-2
```

### Diffusing mode

Mercury models support a unique "diffusing" mode that streams intermediate token states as they are refined, making the diffusion process visible in real time:

```bash
llm -m mercury-2 -o diffusing 1 'Explain quantum computing'
```

### Fill-in-the-middle

The plugin provides a `fim` subcommand for code completion via Mercury coder models:

```bash
llm inception fim --prefix 'def hello(' --suffix '    return greeting'
```

## Model options

All models accept the following options, using `-o name value` syntax:

- `-o temperature 0.7`: The sampling temperature. Higher increases randomness, lower values are more focused and deterministic.
- `-o top_p 0.1`: Nucleus sampling. Use this or temperature but not both.
- `-o max_tokens 200`: Maximum number of tokens to generate.
- `-o diffusing 1`: Enable diffusing mode to stream intermediate token states.

## Available models

- `mercury-2`
- `mercury-coder-small`

## Development

To set up this plugin locally, first checkout the code. Then create a new virtual environment:
```bash
cd llm-inception
python3 -m venv venv
source venv/bin/activate
```
Now install the dependencies and test dependencies:
```bash
pip install -e '.[dev]'
```
To run the tests:
```bash
pytest
```