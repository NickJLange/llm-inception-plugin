## ADDED Requirements

### Requirement: `diffusing` option is available on Mercury models
Both `mercury-2` and `mercury-coder-small` SHALL expose a `diffusing` boolean prompt option accessible via `-o diffusing true`. The option SHALL be declared in the model's `Options` inner class as `diffusing: Optional[bool]` with a default of `None` (treated as disabled).

#### Scenario: Option appears in model help
- **WHEN** `llm -m mercury-2 --help` or `llm models --options` is run
- **THEN** `diffusing` is listed as an available option with a description indicating it enables diffusion-process visualization

#### Scenario: Option accepts true/false string values from CLI
- **WHEN** `-o diffusing true` is passed on the command line
- **THEN** the option is parsed as boolean `True` without error

#### Scenario: Invalid option value is rejected
- **WHEN** `-o diffusing maybe` is passed on the command line
- **THEN** the command exits with a non-zero status and a validation error message

---

### Requirement: `diffusing` is omitted from API requests by default
When `diffusing` is not specified (or is `False`), the plugin SHALL NOT include `diffusing` in the request body sent to the Inception API.

#### Scenario: Default request body contains no `diffusing` field
- **WHEN** `llm -m mercury-2 "hello"` is run without any `-o diffusing` flag
- **THEN** the outgoing request body does NOT contain a `diffusing` key

---

### Requirement: `diffusing=true` injects the parameter into the API request body
When `diffusing` is set to `True`, the plugin SHALL include `"diffusing": true` in the API request body via `extra_body`, alongside standard OpenAI parameters.

#### Scenario: Request body contains diffusing when enabled
- **WHEN** `llm -m mercury-2 "hello" -o diffusing true` is run
- **THEN** the outgoing request body contains `"diffusing": true`

#### Scenario: diffusing does not replace other extra_body fields
- **WHEN** `diffusing` is enabled alongside any other extra_body content already set by the base class
- **THEN** both `diffusing` and the prior extra_body fields are present in the request

---

### Requirement: Streaming output is compatible with `diffusing` mode
When `diffusing=True`, the Inception API may stream intermediate noisy token states before the final output. The plugin SHALL pass these SSE chunks through the standard streaming interface unchanged, so the user sees the refinement process in real time.

#### Scenario: Streamed output includes intermediate tokens when diffusing
- **WHEN** `llm -m mercury-2 "hello" -o diffusing true` is run with streaming active
- **THEN** stdout receives tokens progressively (including any intermediate noisy states) and the final response text is non-empty

#### Scenario: Non-streaming mode still accepts diffusing option
- **WHEN** `llm --no-stream -m mercury-2 "hello" -o diffusing true` is run
- **THEN** the API receives `"diffusing": true` in the request body and the final completion text is returned after the response completes
