# MindzEval + LlamaIndex example

Part of [MindzEval integration examples](../README.md). Run every command below from this `llamaindex/` folder.

A small LlamaIndex `Workflow` SQL agent over `films.db`, connected to [MindzEval](https://github.com/MindzKonnected/mindzeval) via `llamaindex_adapter` in [agent.py](agent.py). (`llamaindex_adapter` also works directly with `NLSQLTableQueryEngine` in one line: `answer = llamaindex_adapter(query_engine)`.)

## Tested compatibility

- Python 3.11 – 3.13 (`mindzeval>=0.2.1,<0.3`)
- `llama-index-core>=0.12,<1`, `llama-index-llms-openai>=0.3,<1`

## Run it

**macOS / Linux**

```bash
git clone https://github.com/MindzKonnected/mindzeval-integration-examples.git
cd mindzeval-integration-examples/llamaindex
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export OPENAI_API_KEY="your-key"
python agent.py
mindzeval lint
mindzeval validate
mindzeval run
```

**Windows (PowerShell)**

```powershell
git clone https://github.com/MindzKonnected/mindzeval-integration-examples.git
cd mindzeval-integration-examples/llamaindex
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
$env:OPENAI_API_KEY = "your-key"
python agent.py
mindzeval lint
mindzeval validate
mindzeval run
```

*(Tip: save your provider key once in `.env` or `.env.mindzeval`—for example `OPENAI_API_KEY=...`, `GEMINI_API_KEY=...`, or `PERPLEXITY_API_KEY=...`—instead of running `export` each session.)*

## What is in the box

| File | What it is |
|---|---|
| `agent.py` | Creates `films.db`, runs the LlamaIndex `Workflow` (`plan` → `run_sql` → `summarize`), and exposes `answer = llamaindex_adapter(...)` |
| `mindzeval.yaml` | Points MindzEval at `agent:answer`, `sqlite:///films.db`, and `judge.yaml`, and sets pass thresholds |
| `dataset.yaml` | 7 cases (9 turns): single turn, multi-turn, clarify, decline, display limit, and negative control |
| `judge.yaml` | AI-as-a-Judge config (`faithfulness` + `sql_adjudicator`) |
| `requirements.txt` | LlamaIndex + MindzEval dependencies |

## What you should see

- `mindzeval lint` validates the config, 7 cases (`9` turns), and `judge.yaml`.
- `mindzeval validate` checks all 7 reference SQL queries against `films.db` (`7 ok`).
- `mindzeval run` runs deterministic SQL/behavior grading plus `faithfulness` + `sql_adjudicator` automatically via `judge: judge.yaml`.

## Try changing things

- **Switch judge provider dynamically:**
  ```bash
  mindzeval run --judge-provider google --judge-model gemini-2.5-flash
  mindzeval run --judge-provider perplexity --judge-model sonar-pro
  ```
- **Skip the judge:** Remove `judge: judge.yaml` from `mindzeval.yaml`.
- **Use `NLSQLTableQueryEngine`:** Replace the workflow with `NLSQLTableQueryEngine` and keep `answer = llamaindex_adapter(query_engine)`.
