# MindzEval + LlamaIndex example

Part of [MindzEval integration examples](../README.md). Run every command below from this `llamaindex/` folder.

A small LlamaIndex workflow SQL agent over a films database, and the few files that connect it to [MindzEval](https://github.com/MindzKonnected/mindzeval). Run it to see MindzEval score a real agent on single questions, a follow-up conversation, and questions the agent should ask about or decline.

The agent code (`agent/`) knows nothing about MindzEval. The only file added for it is `eval_adapter.py`, about 15 lines.

## What you need

- Python 3.11 or newer
- An OpenAI API key (or another provider key if you use `--judge-provider` or swap `agent/llm.py`)

## Run it

**macOS / Linux**

```bash
git clone https://github.com/MindzKonnected/mindzeval-integration-examples.git
cd mindzeval-integration-examples/llamaindex
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export OPENAI_API_KEY="your-key"
python setup_db.py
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
python setup_db.py
mindzeval run
```

`setup_db.py` creates `films.db` with 200 made-up films, so no real data is involved.

*(Tip: with MindzEval `0.2.0+`, you can also save your provider key once in `.env` or `.env.mindzeval`—for example `OPENAI_API_KEY=...`, `GEMINI_API_KEY=...`, or `PERPLEXITY_API_KEY=...`—instead of running `export` each session.)*

## What you should see

Results vary a little between runs because the model's wording changes. Across the 7 cases (9 turns):

- **Display limit (`truncated`):** Two queries match more than 50 rows (`films_after_2000` and `films_rated_above_8`). Because the agent applies `LIMIT 50`, MindzEval flags them as `truncated` while confirming `uncapped accuracy 100%` against the full database.
- **Multi-turn & single-turn accuracy:** All 3 turns of `scifi_then_spain_then_count`, `scifi_from_spain`, and `films_from_japan` are graded against read-only SQL execution.
- **Behaviour accuracy:** The agent asks for clarification on `"Show me the data"`, declines the weather question, and answers the clear Japanese films question.
- **AI Judge (`judge: judge.yaml`):** Automatically scores `faithfulness` against the SQL/rows and runs diagnostic `sql_adjudicator` on any SQL mismatch.
- **Exit code 0** when `uncapped_accuracy` and `behavior_accuracy` meet the `0.9` thresholds in `mindzeval.yaml`.

Open the HTML report in `mindzeval-results/` to see every turn, the SQL, and why each verdict was given.

## What is in the box

| File | What it is |
|---|---|
| `agent/workflow.py` | The LlamaIndex workflow agent: plan, run SQL, summarise. This is "your agent" |
| `agent/llm.py` | The model it uses. Swap in any LlamaIndex LLM |
| `eval_adapter.py` | The only MindzEval-specific code. Turns a question and history into an `AskEvent`, and the workflow result into a result record |
| `mindzeval.yaml` | Points MindzEval at the adapter, database, and `judge.yaml`, and sets pass thresholds |
| `cases/films.yaml` | The test cases: single turn, multi-turn, clarify, decline, and a negative control |
| `judge.yaml` | AI-as-a-Judge config (`faithfulness` + `sql_adjudicator`, MindzEval `>= 0.2.0`) |
| `setup_db.py` | Builds the sample database |

## Try changing things

- **Check the setup without calling the model:** `mindzeval lint` checks the config and cases. `mindzeval validate` runs each reference query against the database.
- **See what would run:** `mindzeval run --list`
- **Run one case:** `mindzeval run --case scifi_from_spain`
- **AI-as-a-Judge (`mindzeval >= 0.2.0`):** `mindzeval.yaml` includes `judge: judge.yaml`, so `mindzeval run` automatically checks answer faithfulness and diagnoses SQL failures. Remove `judge: judge.yaml` to skip the judge, or switch providers dynamically from CLI:
  - OpenAI (default): `mindzeval run`
  - Google Gemini: `mindzeval run --judge-provider google --judge-model gemini-2.5-flash`
  - Perplexity: `mindzeval run --judge-provider perplexity --judge-model sonar-pro`
- **Compare models:** add this to `mindzeval.yaml`, then run again. Every combination runs and the report compares them.

  ```yaml
  matrix:
    model: [gpt-4o-mini, gpt-4o]
  ```
- **Break the agent on purpose:** edit `PROMPT` in `agent/workflow.py` and see which cases change.
- **Use your own agent:** replace the workflow (or plug in `NLSQLTableQueryEngine`), keep the adapter's shape, and point `database.url` at a read-only login.

## Troubleshooting

- **Every turn fails with `agent_crash`, mentioning the API key:** `OPENAI_API_KEY` isn't set in the terminal (or `.env` / `.env.mindzeval`) you ran `mindzeval` from.
- **`mindzeval: command not found`:** the virtual environment isn't active.
- **`SQLite database file not found`:** run `python setup_db.py` first.

## Notes

- Installs `mindzeval>=0.2.0,<0.3` from PyPI via `requirements.txt`.
- Never commit your API key. `.env`, `.env.*`, `env.mindzeval`, and generated files are already in `.gitignore`.
