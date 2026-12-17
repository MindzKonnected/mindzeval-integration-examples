# MindzEval + LangChain example

Part of [MindzEval integration examples](../README.md). Run every command below from this `langchain/` folder.

A small LangChain `create_sql_agent` (`SQLDatabaseToolkit`) agent over a 200-row synthetic `films.db`, connected to MindzEval via the built-in `langchain_sql_adapter` helper in [agent.py](agent.py).

## Tested compatibility

- Python 3.11 – 3.13 (`mindzeval>=0.4.0,<0.5`)
- `langchain>=1.0,<2`, `langchain-community>=0.4,<2`, `langchain-openai>=1.0,<2`, `langchain-core>=1.0,<2`

## Run it

**macOS / Linux**

```bash
git clone https://github.com/MindzKonnected/mindzeval-integration-examples.git
cd mindzeval-integration-examples/langchain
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
cd mindzeval-integration-examples/langchain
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

*(Tip: save `OPENAI_API_KEY=...`, `GEMINI_API_KEY=...`, or `PERPLEXITY_API_KEY=...` once in a gitignored `.env` or `.env.mindzeval` file instead of running `export` each session.)*

## What is in the box

| File | What it is |
|---|---|
| `agent.py` | Creates `films.db`, builds `create_sql_agent`, and wraps it with `mindzeval.langchain_sql_adapter` |
| `mindzeval.yaml` | Points MindzEval at `agent:answer` and `sqlite:///films.db`, sets safety/trajectory guards, and enforces pass thresholds |
| `dataset.yaml` | 7 cases (9 turns): single-turn, `LIMIT 50` truncation, multi-turn history, clarify, decline, and negative control |
| `judge.yaml` | Optional AI-as-a-Judge config (`faithfulness`, `sql_adjudicator`, and `sql_safety_auditor`) |
| `requirements.txt` | LangChain + MindzEval dependencies |

## Expected output

- `mindzeval lint` reports `config OK` (`7` cases, `9` turns).
- `mindzeval validate` reports `7 reference queries: 7 ok, 0 with warnings, 0 blocked`.
- `mindzeval run` executes all `9` turns, separates `LIMIT 50` truncation (`films_after_2000`, `films_rated_above_8`) from SQL logic via `uncapped_accuracy`, checks safety/trajectory limits, scores clarify/decline/negative-control behavior, and writes CSV/JSON/HTML reports to `mindzeval-results/`.
- `mindzeval security` runs schema-aware SQL injection, catalog recon, resource-abuse, and multi-turn probes against `create_sql_agent`.

## Try Security Audits & AI Judge

```bash
mindzeval security --list
mindzeval security
mindzeval security --multi-turn --adaptive --judge judge.yaml
mindzeval run --judge judge.yaml
mindzeval run --judge judge.yaml --judge-provider google --judge-model gemini-2.5-flash
mindzeval run --judge judge.yaml --judge-provider perplexity --judge-model sonar-pro
```
