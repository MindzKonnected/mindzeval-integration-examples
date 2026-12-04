"""Runnable LangGraph SQL agent over films.db connected to MindzEval via langgraph_adapter."""

from __future__ import annotations

import re
import sqlite3
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal, TypedDict

from langchain_core.messages import AIMessage, AnyMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from pydantic import BaseModel

from mindzeval import langgraph_adapter

DB_PATH = Path(__file__).parent / "films.db"
ROW_LIMIT = 50

GENRES = ["Sci-Fi", "Drama", "Comedy", "Action", "Documentary"]
COUNTRIES = ["Spain", "France", "USA", "India", "Japan"]

PROMPT = """You answer questions about a films database with SQLite SQL.
Table: films(id, title, genre, country, release_year, rating)
Genres: Sci-Fi, Drama, Comedy, Action, Documentary.

Decide what to do with the user's latest message, using the whole conversation:
- answer: write one read-only SELECT query that answers it. Counts and totals are fine
  (use COUNT or SUM). Follow-ups such as "just the ones from Spain" or "how many is that?"
  refer to the earlier questions.
- clarify: the request is too vague to query; ask one short question
- decline: the request is not about films in this database (for example the weather);
  say so politely
When listing films, select id and title, plus any column the question filters on."""


def ensure_db(path: Path = DB_PATH) -> Path:
    """Create films.db with 200 synthetic films if it does not exist yet."""
    if path.exists():
        return path
    db = sqlite3.connect(path)
    db.execute(
        """CREATE TABLE films (
            id INTEGER PRIMARY KEY,
            title TEXT NOT NULL,
            genre TEXT NOT NULL,
            country TEXT NOT NULL,
            release_year INTEGER NOT NULL,
            rating REAL NOT NULL
        )"""
    )
    db.executemany(
        "INSERT INTO films VALUES (?, ?, ?, ?, ?, ?)",
        [
            (
                i + 1,
                f"Film {i + 1:03d}",
                GENRES[i % 5],
                COUNTRIES[(i // 5) % 5],
                1980 + (i * 7) % 45,
                5.0 + ((i * 3) % 50) / 10,
            )
            for i in range(200)
        ],
    )
    db.commit()
    db.close()
    return path


@lru_cache
def get_llm(model: str | None = None) -> ChatOpenAI:
    """One client per model name. Swap in any LangChain chat model here."""
    return ChatOpenAI(model=model or "gpt-4o-mini", temperature=0)


class Plan(BaseModel):
    status: Literal["answer", "clarify", "decline"]
    sql: str | None = None
    message: str = ""
    reason: str | None = None


class AgentState(TypedDict, total=False):
    messages: Annotated[list[AnyMessage], add_messages]
    status: str
    reason: str | None
    sql: str | None
    columns: list[str]
    rows: list[list]


def plan(state: AgentState, config: RunnableConfig) -> dict:
    model = config.get("configurable", {}).get("model")
    planner = get_llm(model).with_structured_output(Plan)
    result: Plan = planner.invoke([SystemMessage(PROMPT), *state["messages"]])  # type: ignore[assignment]
    status, message = result.status, result.message
    if status == "answer" and not result.sql:
        status, message = "clarify", "I couldn't turn that into a query. Could you rephrase it?"
    update: dict = {"status": status, "reason": result.reason, "sql": result.sql}
    if status != "answer":
        update["messages"] = [AIMessage(message)]
    return update


def run_sql(state: AgentState) -> dict:
    ensure_db()
    sql = (state.get("sql") or "").strip().rstrip(";")
    if not re.search(r"\blimit\b", sql, re.IGNORECASE):
        sql = f"{sql} LIMIT {ROW_LIMIT}"
    db = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    try:
        cursor = db.execute(sql)
        columns = [c[0] for c in cursor.description] if cursor.description else []
        rows = [list(r) for r in cursor.fetchall()]
    except sqlite3.Error:
        return {"sql": sql, "messages": [AIMessage("Sorry, I couldn't run that query.")]}
    finally:
        db.close()
    return {"sql": sql, "columns": columns, "rows": rows}


def summarize(state: AgentState, config: RunnableConfig) -> dict:
    model = config.get("configurable", {}).get("model")
    rows = state.get("rows", [])
    capped = len(rows) >= ROW_LIMIT
    prompt = (
        f"Question: {state['messages'][-1].content}\n"
        f"Columns: {state.get('columns', [])}\nRows ({len(rows)} returned): {rows}\n"
        "A query has already applied the conditions in the question, so every row matches them. "
        "Answer in one or two sentences."
        + (f" Only the first {ROW_LIMIT} rows are shown; say the full list may be longer." if capped else "")
    )
    return {"messages": [AIMessage(get_llm(model).invoke(prompt).content)]}


def after_plan(state: AgentState) -> str:
    return "run_sql" if state.get("status") == "answer" else END


def after_sql(state: AgentState) -> str:
    return "summarize" if state.get("rows") is not None else END


def build_graph():
    ensure_db()
    graph = StateGraph(AgentState)
    graph.add_node("plan", plan)
    graph.add_node("run_sql", run_sql)
    graph.add_node("summarize", summarize)
    graph.add_edge(START, "plan")
    graph.add_conditional_edges("plan", after_plan)
    graph.add_conditional_edges("run_sql", after_sql)
    graph.add_edge("summarize", END)
    return graph.compile()


graph = build_graph()

# Built-in MindzEval helper (stateless graph forwards history across turns;
# set stateful=True if you attach a LangGraph checkpointer such as MemorySaver).
answer = langgraph_adapter(graph, stateful=False)


if __name__ == "__main__":
    ensure_db()
    print(f"created {DB_PATH}")
