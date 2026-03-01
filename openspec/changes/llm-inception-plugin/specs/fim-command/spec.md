## ADDED Requirements

### Requirement: `llm inception fim` command is registered
The plugin SHALL register an `inception` Click group with a `fim` subcommand via `@llm.hookimpl register_commands`. The command SHALL be accessible as `llm inception fim`.

#### Scenario: Command appears in llm help
- **WHEN** `llm --help` is run after install
- **THEN** `inception` appears as a command group

#### Scenario: fim subcommand appears in group help
- **WHEN** `llm inception --help` is run
- **THEN** `fim` appears as a subcommand with a brief description of fill-in-the-middle completion

---

### Requirement: `fim` accepts `--prefix` and `--suffix` arguments
The `fim` command SHALL require a `--prefix` option (the code before the cursor) and accept an optional `--suffix` option (the code after the cursor, defaulting to empty string). Both SHALL be passed as strings.

#### Scenario: Both prefix and suffix provided
- **WHEN** `llm inception fim --prefix "def add(a, b):" --suffix "return result"` is run
- **THEN** the command executes without error and produces a completion

#### Scenario: Prefix only, no suffix
- **WHEN** `llm inception fim --prefix "def greet(name):"` is run with no `--suffix`
- **THEN** the command executes with an empty suffix and produces a completion

#### Scenario: Missing prefix causes error
- **WHEN** `llm inception fim --suffix "return x"` is run with no `--prefix`
- **THEN** the command exits with a non-zero status and an error indicating `--prefix` is required

---

### Requirement: `fim` accepts a `--model` / `-m` option
The `fim` command SHALL accept a `-m` / `--model` option to select the model for the FIM request. The default SHALL be `mercury-coder-small`.

#### Scenario: Default model is mercury-coder-small
- **WHEN** `llm inception fim --prefix "x ="` is run without `-m`
- **THEN** the outgoing request body contains `"model": "mercury-coder-small"`

#### Scenario: Custom model is sent in request
- **WHEN** `llm inception fim --prefix "x =" -m mercury-2` is run
- **THEN** the outgoing request body contains `"model": "mercury-2"`

---

### Requirement: `fim` calls `/v1/fim/completions` on the Inception API
The `fim` command SHALL send an HTTP POST to `https://api.inceptionlabs.ai/v1/fim/completions` with a JSON body containing `model`, `prompt` (the prefix), and `suffix` fields. It SHALL authenticate using the `inception` API key.

#### Scenario: Correct endpoint and body
- **WHEN** `llm inception fim --prefix "def f():" --suffix "pass"` is run with a valid key
- **THEN** the request goes to `https://api.inceptionlabs.ai/v1/fim/completions` with body `{"model": "mercury-coder-small", "prompt": "def f():", "suffix": "pass", ...}`

#### Scenario: Authorization header is set
- **WHEN** the `inception` key is stored and the command is run
- **THEN** the request includes `Authorization: Bearer <token>`

#### Scenario: Missing key produces clear error
- **WHEN** no `inception` key is configured and no `INCEPTION_API_KEY` env var is set
- **THEN** the command exits with a non-zero status and an error message referencing the missing `inception` key

---

### Requirement: `fim` streams completion text to stdout
The `fim` command SHALL stream the completion text from the API response to stdout. If the API response is streamed (SSE), tokens SHALL be written incrementally. If non-streaming, the full text SHALL be written after the response is complete.

#### Scenario: Completion text is written to stdout
- **WHEN** `llm inception fim --prefix "x = 1 + "` is run with a valid key
- **THEN** stdout contains the completion text (the inferred middle portion of code)

#### Scenario: Exit code is zero on success
- **WHEN** the API returns a successful response
- **THEN** the command exits with status 0

#### Scenario: Non-zero exit on API error
- **WHEN** the API returns a 4xx or 5xx response
- **THEN** the command exits with a non-zero status and prints the error to stderr
