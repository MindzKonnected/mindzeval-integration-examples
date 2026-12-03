# MindzEval integration examples

Runnable examples that show how to connect a SQL agent built with a given framework to [MindzEval](https://github.com/MindzKonnected/mindzeval), so you can see a real score on a real agent.

Each example is a self-contained folder with its own README and `requirements.txt`. Pick the one that matches your framework, open its folder, and follow its README.

| Example | Framework | What it shows |
|---|---|---|
| [`langgraph/`](langgraph/) | LangGraph | A films SQL agent scored on single questions, a follow-up conversation, clarifying questions, refusals and a display limit |
| [`llamaindex/`](llamaindex/) | LlamaIndex | The same films SQL agent built with LlamaIndex Workflows and scored with MindzEval |
| [`crewai/`](crewai/) | CrewAI | The same films SQL agent built as a CrewAI crew with structured output and scored with MindzEval |

## How every example works

- The agent code stays as it is. The only MindzEval-specific code is a small adapter that turns MindzEval's question into the agent's input, and the agent's output into a result record.
- `mindzeval.yaml` points MindzEval at the adapter and the database. The test cases are in `cases/`.
- Run `mindzeval lint`, `mindzeval validate` and `mindzeval run` from the example's folder.

## Before you start

- Python 3.11 or newer.
- Each example's `requirements.txt` installs [`mindzeval`](https://pypi.org/project/mindzeval/) from PyPI alongside the framework packages (`>=0.2.0,<0.3` for examples with `judge:` enabled in `mindzeval.yaml`).
- The examples call a hosted model, so you need an API key for it. Save it once in `.env` or `.env.mindzeval` (auto-loaded in MindzEval `0.2.0+`, and `.env` / `.env.*` / `env.mindzeval` are in `.gitignore`) or export it in your shell. Never commit a key.
- The example databases are small and made up. No real data is involved.

## License

This repository is licensed under the [Apache License 2.0](LICENSE).
