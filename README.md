# MindzEval integration examples

Runnable examples showing how to connect SQL agents built with popular frameworks to [MindzEval](https://github.com/MindzKonnected/mindzeval) using MindzEval's zero-dependency integration helpers (`mindzeval.integrations`).

Each example is a self-contained folder with its own `agent.py`, `mindzeval.yaml`, `dataset.yaml`, `requirements.txt`, and `README.md`.

| Example | Framework | Helper used |
|---|---|---|
| [`langchain/`](langchain/) | LangChain | `mindzeval.langchain_sql_adapter` over `create_sql_agent` |
| [`langgraph/`](langgraph/) | LangGraph | `mindzeval.langgraph_adapter` over `StateGraph` |
| [`llamaindex/`](llamaindex/) | LlamaIndex | `mindzeval.llamaindex_adapter` over `Workflow` / `NLSQLTableQueryEngine` |
| [`crewai/`](crewai/) | CrewAI | `mindzeval.crewai_adapter` over `Crew` / `build_crew` |

## How every example works

- `agent.py` creates a small synthetic `films.db` SQLite database (`200` rows, no real data) and connects your agent to MindzEval in one line via `mindzeval.integrations` (generic `type: python` functions and `type: http` services continue to work the same way).
- `mindzeval.yaml` points MindzEval at `agent:answer` and `sqlite:///films.db`.
- `dataset.yaml` defines 7 cases (`9` turns): single-turn SQL, `LIMIT 50` truncation, multi-turn conversation history, clarify, decline, and a negative control.

## Before you start

- Python 3.11 or newer (`<3.14` for CrewAI).
- Keep each example in its own `.venv` (`pip install -r requirements.txt`) so you only install the framework dependencies you need.
- Each example's `requirements.txt` installs `mindzeval>=0.2.1,<0.3` from PyPI alongside the framework packages.
- Save your LLM key once in `.env` or `.env.mindzeval` (gitignored alongside `.env.*`, `env.mindzeval`, `.venv/`, `films.db`, and `mindzeval-results/`) or export it in your shell. Never commit a key.

## License

This repository is licensed under the [Apache License 2.0](LICENSE).
