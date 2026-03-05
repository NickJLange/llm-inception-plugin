## ADDED Requirements

### Requirement: Plugin registers Mercury models on load
When the `llm-inception` package is installed, the plugin SHALL register exactly two models — `mercury-2` and `mercury-coder-small` — into `llm`'s model registry via the `@llm.hookimpl register_models` hook. Both models SHALL be discoverable via `llm models list`.

#### Scenario: Models appear in registry after install
- **WHEN** `llm-inception` is installed and `llm models list` is executed
- **THEN** both `mercury-2` and `mercury-coder-small` appear in the output

#### Scenario: Plugin loads cleanly with no key set
- **WHEN** no `inception` key is configured and no `INCEPTION_API_KEY` env var is set
- **THEN** `llm plugins` lists the plugin without errors and both models are still registered (authentication failure is deferred to inference time, not load time)

---

### Requirement: Models resolve the `inception` API key
Each Mercury model SHALL declare `needs_key = "inception"` and `key_env_var = "INCEPTION_API_KEY"`. The key SHALL be resolved (in priority order) from: the `--key` CLI flag, `llm keys set inception`, and the `INCEPTION_API_KEY` environment variable.

#### Scenario: Key set via llm keys store
- **WHEN** `llm keys set inception <token>` has been run
- **THEN** `llm -m mercury-2 "hello"` uses that token in the `Authorization: Bearer` header

#### Scenario: Key set via environment variable
- **WHEN** `INCEPTION_API_KEY=<token>` is set in the environment and no key is stored
- **THEN** `llm -m mercury-2 "hello"` uses the env-var token in the `Authorization: Bearer` header

#### Scenario: No key available
- **WHEN** neither a stored key nor `INCEPTION_API_KEY` is present
- **THEN** `llm -m mercury-2 "hello"` exits with a non-zero status and an error message referencing the missing `inception` key

---

### Requirement: Models send chat completion requests to the Inception API
Each model SHALL send HTTP POST requests to `https://api.inceptionlabs.ai/v1/chat/completions` with the correct `model` field and standard OpenAI-format message array.

#### Scenario: Single-turn request body
- **WHEN** `llm -m mercury-2 "What is 2+2?"` is executed with a valid key
- **THEN** the outgoing request body contains `{"model": "mercury-2", "messages": [{"role": "user", "content": "What is 2+2?"}], ...}`

#### Scenario: Correct API base URL
- **WHEN** any Mercury model makes a request
- **THEN** the request host is `api.inceptionlabs.ai` and the path is `/v1/chat/completions`

---

### Requirement: Models support streaming
Both models SHALL have `can_stream = True`. When streamed, tokens SHALL be yielded incrementally as they arrive from the API's server-sent events (SSE) stream.

#### Scenario: Streaming mode yields tokens progressively
- **WHEN** `llm -m mercury-2 "Count to five"` is run (streaming is default)
- **THEN** partial tokens are written to stdout before the full response is complete

#### Scenario: Non-streaming mode collects full response
- **WHEN** `llm --no-stream -m mercury-2 "Count to five"` is run
- **THEN** the full response is written to stdout only after the API response is complete

---

### Requirement: Models maintain conversation history
Both models SHALL reconstruct prior conversation turns from `conversation.responses` and include them as earlier messages in the `messages` array when a conversation is active.

#### Scenario: Multi-turn conversation includes history
- **WHEN** a conversation is started and a second prompt is sent in the same session
- **THEN** the second API request's `messages` array includes the first user prompt and assistant reply before the new user message

---

### Requirement: Models report token usage
Both models SHALL call `response.set_usage(input=N, output=M)` using the `usage` object returned by the Inception API when present in the response.

#### Scenario: Token counts recorded in logs
- **WHEN** a completion is received that includes a `usage` field
- **THEN** `llm logs -n 1 --json` shows non-zero `input_tokens` and `output_tokens` for that response
