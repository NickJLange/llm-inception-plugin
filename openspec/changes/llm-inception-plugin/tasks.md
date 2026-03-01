## 1. Repository Scaffolding

- [x] 1.1 Create `pyproject.toml` with project name `llm-inception`, version `0.1.0`, dependencies (`llm >= 0.17`, `httpx`), and entry point `[project.entry-points.llm] inception = "llm_inception"`
- [x] 1.2 Create `llm_inception.py` with top-level imports (`llm`, `click`, `httpx`, `pydantic`) and empty `register_models` and `register_commands` hookimpl stubs decorated with `@llm.hookimpl`
- [x] 1.3 Create `tests/` directory with empty `__init__.py`, a `conftest.py` placeholder, and stub test files `test_model_registration.py`, `test_diffusing_option.py`, `test_fim_command.py`
- [x] 1.4 Create `.gitignore` (Python standard + `dist/`, `*.egg-info/`, `.env`), initialize git repo, and make initial commit `chore: scaffold llm-inception package`
- [x] 1.5 Install the package in editable mode (`pip install -e ".[dev]"`) and confirm `llm plugins` lists `llm-inception` without errors
  - Note: must install into llm's own venv: `/opt/homebrew/Cellar/llm/0.28/libexec/bin/python3.14 -m pip install -e .`
  - Note: added `[tool.setuptools] py-modules = ["llm_inception"]` to pyproject.toml to fix editable install auto-discovery

## 2. Live API Verification (resolve design open questions)

- [ ] 2.1 Using a valid `INCEPTION_API_KEY`, run `curl https://api.inceptionlabs.ai/v1/models -H "Authorization: Bearer $INCEPTION_API_KEY"` and record the exact model ID strings returned
- [ ] 2.2 Send a test chat completion to `/v1/chat/completions` with model `mercury-coder-small` and confirm it responds (or document that it is FIM-only and must not be registered as a Chat model)
- [ ] 2.3 Send a streaming request with `"diffusing": true` and capture several raw SSE lines; confirm intermediate tokens arrive as standard `choices[0].delta.content` chunks or document the actual field structure
- [ ] 2.4 Update the model ID constants in `llm_inception.py` and the SSE fixture data in `tests/conftest.py` based on findings from 2.1–2.3; update `design.md` Open Questions with answers

## 3. Core Model Registration

- [x] 3.1 Implement `InceptionChat` class: subclass `llm.default_plugins.openai_models.Chat`, set `needs_key = "inception"`, `key_env_var = "INCEPTION_API_KEY"`, `api_base = "https://api.inceptionlabs.ai/v1"`, and per-instance `model_id` / `model_name`
- [x] 3.2 Implement `InceptionAsyncChat` class: same attributes as `InceptionChat` but subclassing `AsyncChat`
- [x] 3.3 Implement `register_models` hookimpl: call `register()` for both `mercury-2` and `mercury-coder-small` as paired sync+async instances
- [x] 3.4 Confirm `llm models list` shows both `mercury-2` and `mercury-coder-small` in the output after editable install
- [ ] 3.5 Confirm `llm -m mercury-2 "hello"` with a valid key succeeds and returns text; commit `feat: register mercury-2 and mercury-coder-small models`

## 4. Diffusing Option

- [x] 4.1 Add `Options` inner class to `InceptionChat` (and `InceptionAsyncChat`) inheriting from the base `Options`, declaring `diffusing: Optional[bool] = Field(description="Stream intermediate diffusion token states", default=None)`
- [x] 4.2 Override `build_kwargs(self, prompt, stream)` in `InceptionChat`: call `super().build_kwargs()`, then if `prompt.options.diffusing` is `True` merge `{"diffusing": True}` into `kwargs["extra_body"]` without overwriting existing keys
- [x] 4.3 Confirm `llm -m mercury-2 --help` or `llm models --options` lists `diffusing` with its description
  - Note: pass options as kwargs to model.prompt(), not as options=dict (llm 0.28 uses **options signature)
- [ ] 4.4 Confirm `-o diffusing true` sends `"diffusing": true` in the request body (inspect via a debug proxy or the mocked test); commit `feat: add diffusing option to Mercury models`

## 5. FIM Command

- [x] 5.1 Implement `register_commands` hookimpl: create a `@cli.group()` named `inception` with docstring `"Commands for the llm-inception plugin"`
- [x] 5.2 Add `fim` subcommand under the `inception` group with: `--prefix TEXT` (required), `--suffix TEXT` (optional, default `""`), `-m / --model TEXT` (default `"mercury-coder-small"`), docstring `"Fill-in-the-middle code completion via the Inception API"`
- [x] 5.3 In the `fim` body: resolve the `inception` key via `llm.get_key("", "inception", "INCEPTION_API_KEY")`; raise a `click.ClickException` with a clear message if absent
- [x] 5.4 POST to `https://api.inceptionlabs.ai/v1/fim/completions` using `httpx` with body `{"model": model, "prompt": prefix, "suffix": suffix}` and header `Authorization: Bearer <key>`; stream the response and write each text chunk to stdout
- [x] 5.5 Handle non-2xx HTTP responses: print error details to stderr and `sys.exit(1)`
- [x] 5.6 Confirm `llm inception --help` shows `fim` and `llm inception fim --help` shows all three options; commit `feat: add llm inception fim command`

## 6. Unit Tests (no HTTP)

- [x] 6.1 `test_model_registration.py`: assert `llm.get_models()` contains models with IDs `mercury-2` and `mercury-coder-small` after plugin load; assert each has `needs_key == "inception"` and `key_env_var == "INCEPTION_API_KEY"`
- [x] 6.2 `test_model_registration.py`: assert plugin loads without error when no key is set (no exception raised during import or `register_models`)
- [x] 6.3 `test_diffusing_option.py`: assert `Options(diffusing=None)` is valid; assert `Options(diffusing=True)` is valid; assert `Options(diffusing="maybe")` raises a `ValidationError`
- [x] 6.4 `test_diffusing_option.py`: construct a mock `prompt` with `options.diffusing = None` and assert `build_kwargs()` output does not contain `"diffusing"` in `extra_body`
- [x] 6.5 `test_diffusing_option.py`: construct a mock `prompt` with `options.diffusing = True` and assert `build_kwargs()` output contains `extra_body["diffusing"] == True` without clobbering any pre-existing `extra_body` keys

## 7. Mocked HTTP Integration Tests

- [x] 7.1 `conftest.py`: implement `sse_response(tokens)` helper that builds a valid SSE byte stream (`data: {"choices":[{"delta":{"content":"..."}}]}\n\n`) from a list of token strings; implement a final `data: [DONE]\n\n` terminator
- [x] 7.2 `test_model_registration.py`: using `respx`, mock `POST https://api.inceptionlabs.ai/v1/chat/completions` → SSE response; call `mercury-2.prompt("hi", stream=True)`; assert request body has correct `model` and `messages`; assert `Authorization: Bearer test-key` header present; assert yielded text matches fixture tokens
- [x] 7.3 `test_model_registration.py`: same mock but `stream=False`; assert full response text collected correctly and `response.text()` returns expected string
- [ ] 7.4 `test_model_registration.py`: simulate a two-turn conversation using `llm`'s conversation API; assert the second mocked request's `messages` array includes the first user prompt and assistant reply before the new user message
- [x] 7.5 `test_model_registration.py`: mock response includes `"usage": {"prompt_tokens": 10, "completion_tokens": 20}`; assert `response.usage.input == 10` and `response.usage.output == 20` after completion
- [x] 7.6 `test_diffusing_option.py`: mock POST endpoint; call `mercury-2.prompt("hi", stream=True)` with `diffusing=True` option; assert outgoing request body contains `"diffusing": true`
- [x] 7.7 `test_fim_command.py`: using `respx` + Click `CliRunner`, invoke `llm inception fim --prefix "x =" --suffix "1"`; assert request goes to `https://api.inceptionlabs.ai/v1/fim/completions`; assert body contains `{"model": "mercury-coder-small", "prompt": "x =", "suffix": "1"}`; assert stdout contains fixture completion text; assert exit code 0
- [x] 7.8 `test_fim_command.py`: invoke `fim` with no key set; assert exit code non-zero and stderr contains "inception"
- [x] 7.9 `test_fim_command.py`: mock endpoint returns 400; assert exit code non-zero and stderr contains error detail
- [x] 7.10 `test_fim_command.py`: invoke `fim --prefix "x ="` with no `--suffix`; assert outgoing body has `"suffix": ""`
- [x] 7.11 `test_fim_command.py`: invoke `fim --prefix "x =" -m mercury-2`; assert outgoing body has `"model": "mercury-2"`

## 8. Live Integration Tests (opt-in)

- [x] 8.1 Add a `pytest` mark `@pytest.mark.live` and a `conftest.py` fixture that skips all `live`-marked tests when `INCEPTION_API_KEY` is not set; document in README how to run with `pytest -m live`
- [x] 8.2 Write `test_live_chat.py`: call `mercury-2.prompt("Say hi")` with the real key; assert response text is a non-empty string
- [x] 8.3 Write `test_live_fim.py`: invoke `llm inception fim --prefix "def add(a, b):\n    "` with the real key; assert stdout is non-empty and exit code is 0

## 9. CI Configuration

- [x] 9.1 Create `.github/workflows/ci.yml`: trigger on push and pull_request to `main`; matrix over Python 3.10, 3.11, 3.12; steps: checkout, setup-python, `pip install -e ".[dev]"`, `pytest tests/ -m "not live" --tb=short`
- [x] 9.2 Add `[project.optional-dependencies] dev = ["pytest", "respx", "pytest-asyncio"]` to `pyproject.toml`; confirm CI passes locally with `pytest tests/ -m "not live"`

## 10. Packaging and Distribution

- [x] 10.1 Finalize `pyproject.toml`: add `description`, `readme = "README.md"`, `license`, `classifiers` (Programming Language :: Python :: 3, License :: OSI Approved :: Apache Software License), `[project.urls]` with Homepage and Changelog
- [x] 10.2 Write `README.md`: installation (`llm install llm-inception`), key setup (`llm keys set inception`), basic usage (`llm -m mercury-2 "..."`), diffusing option (`-o diffusing true` with explanation), FIM command (`llm inception fim --prefix ... --suffix ...`), and model table
- [x] 10.3 Create `CHANGELOG.md` with `## 0.1.0 — Initial release` section listing all three capabilities
- [ ] 10.4 Build distributions: `python -m build`; install the wheel into a clean `llm` environment with `llm install dist/llm_inception-0.1.0-py3-none-any.whl`; run a final smoke test
- [ ] 10.5 Publish to PyPI: `python -m twine upload dist/*`; confirm `llm install llm-inception` works from PyPI
