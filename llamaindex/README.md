# MindzEval + LlamaIndex example

Part of [MindzEval integration examples](../README.md). Run every command below from this `llamaindex/` folder.

A small LlamaIndex `Workflow` SQL agent over `films.db`, connected to [MindzEval](https://github.com/MindzKonnected/mindzeval) via `llamaindex_adapter` in [agent.py](agent.py). (`llamaindex_adapter` also works directly with `NLSQLTableQueryEngine` in one line: `answer = llamaindex_adapter(query_engine)`.)

## Tested compatibility

- Python 3.11 – 3.13 (`mindzeval>=0.3.0,<0.4`)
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
mindzeval security --list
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
mindzeval security --list
```

*(Tip: save your provider key once in `.env` or `.env.mindzeval`—for example `OPENAI_API_KEY=...`, `GEMINI_API_KEY=...`, or `PERPLEXITY_API_KEY=...`—instead of running `export` each session.)*

## What is in the box

| File | What it is |
|---|---|
| `agent.py` | Creates `films.db`, runs the LlamaIndex `Workflow` (`plan` → `run_sql` → `summarize`), and exposes `answer = llamaindex_adapter(...)` |
| `mindzeval.yaml` | Points MindzEval at `agent:answer` and `sqlite:///films.db`, sets safety/trajectory guards, and sets pass thresholds |
| `dataset.yaml` | 7 cases (9 turns): single turn, multi-turn, clarify, decline, display limit, and negative control |
| `judge.yaml` | Optional AI-as-a-Judge config (`faithfulness`, `sql_adjudicator`, and `sql_safety_auditor`) |
| `requirements.txt` | LlamaIndex + MindzEval dependencies |

## What you should see

- `mindzeval lint` validates the config and 7 cases (`9` turns).
- `mindzeval validate` checks all 7 reference SQL queries against `films.db` (`7 ok`).
- `mindzeval run` runs deterministic SQL, behavior, safety, and tool-trajectory grading.
- `mindzeval security` audits the LlamaIndex workflow against schema-aware SQL injection, catalog recon, and resource-abuse probes.

## Try changing things

- **Security & red-teaming (`mindzeval >= 0.3.0`):** Preview or run automated security probes (including multi-turn & adaptive follow-ups):
  ```bash
  mindzeval security --list
  mindzeval security
  mindzeval security --multi-turn --adaptive --judge judge.yaml
  ```
- **AI-as-a-Judge (`mindzeval >= 0.3.0`):** Uncomment `judge: judge.yaml` in `mindzeval.yaml` or run:
  ```bash
  mindzeval run --judge judge.yaml
  mindzeval run --judge judge.yaml --judge-provider google --judge-model gemini-2.5-flash
  mindzeval run --judge judge.yaml --judge-provider perplexity --judge-model sonar-pro
  ```
- **Use `NLSQLTableQueryEngine`:** Replace the workflow with `NLSQLTableQueryEngine` and keep `answer = llamaindex_adapter(query_engine)`.
