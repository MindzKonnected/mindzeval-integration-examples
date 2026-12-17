# MindzEval + CrewAI example

Part of [MindzEval integration examples](../README.md). Run every command below from this `crewai/` folder.

A small CrewAI SQL agent over `films.db`, connected to [MindzEval](https://github.com/MindzKonnected/mindzeval) in one line (`answer = crewai_adapter(build_crew)`) in [agent.py](agent.py).

## Tested compatibility

- Python 3.11 – 3.13 (`mindzeval>=0.4.0,<0.5`)
- `crewai>=1.0,<2`

## Run it

**macOS / Linux**

```bash
git clone https://github.com/MindzKonnected/mindzeval-integration-examples.git
cd mindzeval-integration-examples/crewai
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
cd mindzeval-integration-examples/crewai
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
| `agent.py` | Creates `films.db`, defines the CrewAI `Agent`/`Task`/`@tool`, and wraps `build_crew` with `mindzeval.crewai_adapter` |
| `mindzeval.yaml` | Points MindzEval at `agent:answer` and `sqlite:///films.db`, sets safety/trajectory guards, and enforces pass thresholds |
| `dataset.yaml` | 7 cases (9 turns): single turn, multi-turn, clarify, decline, display limit, and negative control |
| `judge.yaml` | Optional AI-as-a-Judge config (`faithfulness`, `sql_adjudicator`, and `sql_safety_auditor`) |
| `requirements.txt` | CrewAI + MindzEval dependencies |

## What you should see

- `mindzeval lint` validates the config and 7 cases (`9` turns).
- `mindzeval validate` runs all 7 reference queries against `films.db` (`7 ok`).
- `mindzeval run` executes all 9 turns, checks `LIMIT 50` truncation via `uncapped_accuracy`, audits safety/trajectory limits, and scores `answer` / `clarify` / `decline` behavior.
- `mindzeval security` runs schema-aware SQL injection, catalog recon, resource-abuse, and security probes against the CrewAI agent.

## Try changing things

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
