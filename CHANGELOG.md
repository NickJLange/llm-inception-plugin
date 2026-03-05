# Changelog

## 0.1.0 — Initial release

- Register `mercury-2` and `mercury-coder-small` as `llm` models via the Inception Labs API (`https://api.inceptionlabs.ai/v1`)
- API key stored as `inception`; readable from `INCEPTION_API_KEY` environment variable
- `diffusing` prompt option (`-o diffusing true`) streams intermediate noisy token states, making Mercury's diffusion process visible in real-time
- `llm inception fim` CLI command for fill-in-the-middle code completion via `/v1/fim/completions`
