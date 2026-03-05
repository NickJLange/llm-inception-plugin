## Context

`llm` is a CLI and Python library (Simon Willison's datasette project) with a plugin system built on pluggy. Plugins register models by implementing `register_models(register)` with the `@llm.hookimpl` decorator. The `llm.default_plugins.openai_models` module ships `Chat` and `AsyncChat` — battle-tested base classes that handle OpenAI-style chat completions including streaming, conversation history, and token reporting. Any OpenAI-compatible API can reuse these by overriding a handful of attributes.

Inception Labs' Mercury API is OpenAI-compatible at `https://api.inceptionlabs.ai/v1`. It adds one non-standard parameter (`diffusing`) and one non-standard endpoint (`/v1/fim/completions`).

## Goals / Non-Goals

**Goals:**
- Register `mercury-2` and `mercury-coder-small` as models usable with `llm -m mercury-2 "..."`
- Expose the `diffusing` streaming option via `-o diffusing true`
- Provide `llm inception fim --prefix <code> --suffix <code>` for fill-in-the-middle
- Full test coverage with no live API calls required
- Installable via `llm install llm-inception` from PyPI

**Non-Goals:**
- Dynamic model discovery from `/v1/models` (hardcoded list; simpler and more reliable)
- Exposing every Inception-specific parameter (start with `diffusing`; extend later)
- Supporting Azure / AWS Bedrock deployment paths for Mercury (separate adapters, different auth)
- A separate async CLI path (async variants exist for programmatic use, not CLI)

## Decisions

### 1. Subclass `Chat` / `AsyncChat` rather than implementing `llm.Model` from scratch

**Chosen:** Subclass `llm.default_plugins.openai_models.Chat` (sync) and `AsyncChat` (async).

**Rationale:** These base classes already implement streaming, conversation history reconstruction, tool call handling, schema support, and token-usage reporting. Mercury's API is OpenAI-compatible, so all of that works without modification. Implementing `llm.Model.execute()` from scratch would duplicate ~200 lines and introduce divergence over time.

**Alternative considered:** Implement `execute()` directly with `httpx` — gives full control but sacrifices all the free functionality above.

**How we override:** Set class attributes (`needs_key`, `key_env_var`, `api_base`, `model_name`) and override `build_kwargs()` to inject Mercury-specific extras into `extra_body`.

```python
class InceptionChat(Chat):
    needs_key = "inception"
    key_env_var = "INCEPTION_API_KEY"

    def build_kwargs(self, prompt, stream):
        kwargs = super().build_kwargs(prompt, stream)
        extra = {}
        if prompt.options.diffusing:
            extra["diffusing"] = True
        if extra:
            kwargs["extra_body"] = {**kwargs.get("extra_body", {}), **extra}
        return kwargs
```

### 2. Hardcode the model list rather than fetching from `/v1/models`

**Chosen:** Statically register two models at plugin load time.

**Rationale:** Inception does not yet publish a stable `/v1/models` listing. Dynamic fetching would require a network call at `llm` startup (or a cached JSON file with its own staleness logic), add failure modes, and complicate testing. The model list is small and unlikely to change faster than a package release.

**Alternative considered:** Cache-and-fetch pattern (same approach as `llm-openrouter`) — worthwhile once Inception publishes a stable models endpoint.

**Models registered:**
| `model_id` (llm) | `model_name` (API) | Notes |
|---|---|---|
| `mercury-2` | `mercury-2` | Flagship reasoning model |
| `mercury-coder-small` | `mercury-coder-small` | Code model, also used for FIM |

### 3. `diffusing` parameter via `extra_body` in `build_kwargs`

**Chosen:** Add `diffusing: Optional[bool]` to the `Options` inner class; inject into `extra_body` in `build_kwargs()`.

**Rationale:** The OpenAI Python client forwards `extra_body` fields to the API transparently. This is the same pattern `llm-openrouter` uses for `reasoning` and `provider` fields, and it keeps the parameter out of the standard kwargs dict (which the base class may validate).

**Behaviour:** When `diffusing=True`, the Inception API streams intermediate token states as they are refined. These arrive as standard SSE chunks — the base `Chat` streaming logic handles them without modification. The user sees the tokens evolve in real time.

### 4. FIM as a CLI command, not a model

**Chosen:** Register a `llm inception fim` Click subcommand via `register_commands(cli)`.

**Rationale:** FIM is structurally a two-part input (prefix + suffix) → single completion, not a conversation or chat. `llm`'s `Model` interface models a prompt-in / text-out conversation. Shoehorning FIM into a model would require abusing the prompt format (e.g., special delimiters). A dedicated CLI command is cleaner, more discoverable, and easier to test.

**Alternative considered:** A dedicated `FimModel` subclass with a custom `execute()` that parses the prompt for `<PRE>` / `<SUF>` markers — possible but fragile and non-standard.

**Implementation:** The command uses `httpx` directly to call `/v1/fim/completions`, reads the API key via `llm.get_key("", "inception", "INCEPTION_API_KEY")`, and streams the response to stdout.

```
llm inception fim --prefix "def add(a, b):" --suffix "return result" -m mercury-coder-small
```

### 5. Testing strategy: `respx` for httpx mocking, no live calls

**Chosen:** `pytest` + `respx` to intercept `httpx` requests at the transport layer.

**Rationale:** `respx` integrates cleanly with `httpx` (which the OpenAI client uses underneath) and lets us assert on request bodies, headers, and return controlled SSE payloads. This gives real end-to-end coverage of the serialization/deserialization path without any network dependency.

**Test layers:**
1. **Unit**: Model registration (correct IDs, key names), Options validation, `build_kwargs` output
2. **Integration (mocked)**: Full `execute()` call through mocked HTTP — verifies streaming, conversation history, `diffusing` body injection, token usage
3. **Integration (live, opt-in)**: Skipped unless `INCEPTION_API_KEY` is set in environment — smoke test only

## Risks / Trade-offs

- **`build_kwargs` API stability** → `Chat.build_kwargs` is an internal method; a future `llm` version could rename or restructure it. Mitigation: pin `llm >= 0.17, < 1.0` and run CI against the installed version.

- **`diffusing` stream format** → The intermediate tokens are under-documented. If Inception changes the SSE format, streaming may silently degrade. Mitigation: integration tests capture a snapshot of a `diffusing` response and assert on its shape.

- **FIM endpoint auth pattern** → If Inception changes auth for the FIM endpoint (e.g., requires a different header), the `fim` command breaks independently of the chat models. Mitigation: the FIM command is isolated; it can be patched without touching model registration.

- **Model ID drift** → If Inception renames `mercury-2` at the API level, completions will 404. Mitigation: document the mapping in README; expose `model_name` separately from `model_id` so they can diverge without breaking the user-facing ID.

- **No `/v1/models` endpoint** → We cannot auto-discover new models. Mitigation: this is a known non-goal; new models require a package release.

## Open Questions

1. **Exact model ID strings**: Are the API-side model identifiers precisely `mercury-2` and `mercury-coder-small`, or do they carry version suffixes (e.g., `mercury-2-20260101`)? Verify via a live `curl` before writing the registration constants.

2. **Does `mercury-coder-small` support chat completions?** Or is it FIM-only? If FIM-only, it should not be registered as a `Chat` model.

3. **`diffusing` stream format**: Do intermediate tokens arrive as standard `choices[0].delta.content` SSE chunks, or in a separate field? Need to test with a live key before finalising the streaming assertion fixtures.

4. **Token usage on FIM responses**: Does `/v1/fim/completions` return a `usage` object? Should the `fim` command report it?

5. **Future models**: Should `mercury-2` be aliased as `inception/mercury-2` (provider-prefixed) to avoid collisions if other plugins register a `mercury-2`?
