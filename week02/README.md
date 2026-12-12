# Week 2: Multi-Model AI Chat Backend

This project implements the internship Week 2 provider-adapter practical. It provides a deterministic offline mock backend, optional OpenAI and Gemini adapters, bounded conversation history, streaming simulation, tool-call validation, error classification, and an evidence record.

## Setup

Python 3.11 or 3.12 is recommended. The mock path uses only the Python standard library; no package installation or internet access is required.

Optional real-provider paths require SDKs installed in a separate virtual environment:

```bash
python -m venv .venv
# macOS/Linux: source .venv/bin/activate
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
pip install openai google-genai
```

Set credentials only in the local environment when testing a real provider. Never commit them:

```text
OPENAI_API_KEY=...
GEMINI_API_KEY=...
```

## Execution

From the `week02` directory:

```bash
python provider.py
python w2stream.py
python w2stream.py --interrupt
python -m unittest discover -s . -p "test_*.py"
```

The default command is deterministic `MOCK` mode and does not make network calls. Optional real calls are explicit:

```bash
python provider.py --provider openai "Give one short study tip."
python provider.py --provider gemini "Give one short study tip."
```

With no prompt argument, `provider.py` starts an interactive command-line chat. Type a message, inspect the normalized JSON result, and type `exit` or `quit` to finish without an exception.

## Architecture and credential boundary

```text
CLI client -> application provider adapter -> selected provider API
                 |                          (OpenAI or Gemini)
                 +-- reads API key locally from environment only
```

The client sends text to the application server/adapter. The adapter selects a provider, validates the prompt, normalizes the response, and is the only component that reads `OPENAI_API_KEY` or `GEMINI_API_KEY`. Keys are never sent to the CLI output, source control, or provider selector. Before a real network call, the adapter checks that the required local credential and SDK are available; missing configuration raises a clear local error.

Real-provider behavior is environment- and account-dependent. It must not be reported as tested unless it was actually executed.

## Design

- `provider.py` validates prompts, selects mock/OpenAI/Gemini, normalizes responses, bounds independent conversation histories to five user/assistant turns, estimates hypothetical cost, and exposes visible error results.
- `w2stream.py` uses an async generator to simulate three chunks, reports interruption without crashing, dispatches one fixed safe tool, and rejects unknown tool names.
- `fixtures/responses.json` contains independent valid-text, empty-text, and exception fixtures used to describe response handling.
- The mock error fixtures demonstrate timeout, empty response, 401, 429, and 503 handling. A 401 is not retryable; 429 and 503 are classified as potentially retryable, but this small demo does not perform unbounded retries.
- API keys are read from environment variables only and are never included in logs or results.

## Known limitations

The optional provider adapters are thin examples and do not implement production retry, authentication middleware, telemetry, cancellation, or provider-specific streaming event parsing. The cost values are explicitly hypothetical examples, not current provider prices. Real provider calls were not run for the offline evidence record.
