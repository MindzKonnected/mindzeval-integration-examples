# MindzEval + LangGraph example

Part of [MindzEval integration examples](../README.md). Run every command below from this `langgraph/` folder.

A small LangGraph SQL agent over `films.db`, connected to [MindzEval](https://github.com/MindzKonnected/mindzeval) with one line (`answer = langgraph_adapter(graph, stateful=False)`) in [agent.py](agent.py).

## Tested compatibility

- Python 3.11 – 3.13 (`mindzeval>=0.3.0,<0.4`)
- `langgraph>=1.2,<2`, `langchain-core>=1.0,<2`, `langchain-openai>=1.0,<2`

## Run it

**macOS / Linux**

```bash
git clone https://github.com/MindzKonnected/mindzeval-integration-examples.git
cd mindzeval-integration-examples/langgraph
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
cd mindzeval-integration-examples/langgraph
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
| `agent.py` | Creates `films.db`, defines the LangGraph `StateGraph` (`plan` → `run_sql` → `summarize`), and wraps it via `mindzeval.langgraph_adapter` |
| `mindzeval.yaml` | Points MindzEval at `agent:answer` and `sqlite:///films.db`, sets safety/trajectory guards, and enforces pass thresholds |
| `dataset.yaml` | 7 cases (9 turns): single turn, multi-turn, clarify, decline, display limit, and negative control |
| `judge.yaml` | Optional AI-as-a-Judge config (`faithfulness`, `sql_adjudicator`, and `sql_safety_auditor`) |
| `requirements.txt` | LangGraph + MindzEval dependencies |

## What you should see

- `mindzeval lint` checks the config and 7 cases (`9` turns).
- `mindzeval validate` runs all 7 reference queries against `films.db` (`7 ok`).
- `mindzeval run` executes all 9 turns: `films_after_2000` (107 rows) and `films_rated_above_8` (76 rows) show `truncated` at `LIMIT 50` while `uncapped_accuracy` scores `100%`, and `behavior_accuracy`, safety, and trajectory checks are graded automatically.
- `mindzeval security` runs schema-aware SQL injection, catalog recon, and resource-abuse probes against the LangGraph workflow.

## Try changing things

- **Stateful checkpointer mode:** Attach `MemorySaver()` when compiling `graph` and switch to `langgraph_adapter(graph, stateful=True)` so only new messages are sent with `thread_id=session_id`.
- **Security & red-teaming (`mindzeval >= 0.3.0`):** Preview or run automated security probes (including multi-turn & adaptive follow-ups):
  ```bash
  mindzeval security --list
  mindzeval security
  mindzeval security --multi-turn --adaptive --judge judge.yaml
  ```
- **AI-as-a-Judge (`mindzeval >= 0.3.0`):** Add `judge: judge.yaml` to `mindzeval.yaml` or run:
  ```bash
  mindzeval run --judge judge.yaml
  mindzeval run --judge judge.yaml --judge-provider google --judge-model gemini-2.5-flash
  mindzeval run --judge judge.yaml --judge-provider perplexity --judge-model sonar-pro
  ```
- **Compare models:** Add a `matrix:` block to `mindzeval.yaml` (`model: [gpt-4o-mini, gpt-4o]`).
