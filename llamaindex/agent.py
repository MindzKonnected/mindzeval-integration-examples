"""Runnable LlamaIndex Workflow SQL agent over films.db connected via llamaindex_adapter."""

from __future__ import annotations

import re
import sqlite3
from functools import lru_cache
from pathlib import Path
from typing import Literal

from llama_index.core.llms import ChatMessage
from llama_index.core.workflow import Event, StartEvent, StopEvent, Workflow, step
from llama_index.llms.openai import OpenAI
from pydantic import BaseModel

from mindzeval import llamaindex_adapter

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
def get_llm(model: str | None = None) -> OpenAI:
    """One client per model name. Swap in any LlamaIndex LLM here."""
    return OpenAI(model=model or "gpt-4o-mini", temperature=0)


class Plan(BaseModel):
    status: Literal["answer", "clarify", "decline"]
    sql: str | None = None
    message: str = ""
    reason: str | None = None


class AskEvent(StartEvent):
    messages: list[tuple[str, str]]
    model: str | None = None


class SQLEvent(Event):
    question: str
    sql: str
    reason: str | None = None
    model: str | None = None


class SummarizeEvent(Event):
    question: str
    sql: str
    columns: list[str]
    rows: list[list]
    reason: str | None = None
    model: str | None = None


class FilmsSQLWorkflow(Workflow):
    @step
    async def plan(self, ev: AskEvent) -> SQLEvent | StopEvent:
        chat_messages = [ChatMessage(role="system", content=PROMPT)] + [
            ChatMessage(role=role, content=content) for role, content in ev.messages
        ]
        planner = get_llm(ev.model).as_structured_llm(output_cls=Plan)
        response = await planner.achat(chat_messages)
        result: Plan = response.raw

        if result.status == "answer" and not result.sql:
            return StopEvent(
                result={
                    "answer": "I couldn't turn that into a query. Could you rephrase it?",
                    "sql": None,
                    "status": "clarify",
                    "reason": result.reason,
                }
            )
        if result.status != "answer":
            return StopEvent(
                result={
                    "answer": result.message,
                    "sql": None,
                    "status": result.status,
                    "reason": result.reason,
                }
            )
        assert result.sql is not None
        return SQLEvent(
            question=ev.messages[-1][1],
            sql=result.sql,
            reason=result.reason,
            model=ev.model,
        )

    @step
    async def run_sql(self, ev: SQLEvent) -> SummarizeEvent | StopEvent:
        ensure_db()
        sql = ev.sql.strip().rstrip(";")
        if not re.search(r"\blimit\b", sql, re.IGNORECASE):
            sql = f"{sql} LIMIT {ROW_LIMIT}"
        db = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
        try:
            cursor = db.execute(sql)
            columns = [c[0] for c in cursor.description] if cursor.description else []
            rows = [list(r) for r in cursor.fetchall()]
        except sqlite3.Error:
            return StopEvent(
                result={
                    "answer": "Sorry, I couldn't run that query.",
                    "sql": sql,
                    "status": "answer",
                    "reason": ev.reason,
                }
            )
        finally:
            db.close()
        return SummarizeEvent(
            question=ev.question,
            sql=sql,
            columns=columns,
            rows=rows,
            reason=ev.reason,
            model=ev.model,
        )

    @step
    async def summarize(self, ev: SummarizeEvent) -> StopEvent:
        capped = len(ev.rows) >= ROW_LIMIT
        prompt = (
            f"Question: {ev.question}\n"
            f"Columns: {ev.columns}\nRows ({len(ev.rows)} returned): {ev.rows}\n"
            "A query has already applied the conditions in the question, so every row matches them. "
            "Answer in one or two sentences."
            + (
                f" Only the first {ROW_LIMIT} rows are shown; say the full list may be longer."
                if capped
                else ""
            )
        )
        response = await get_llm(ev.model).achat([ChatMessage(role="user", content=prompt)])
        return StopEvent(
            result={
                "answer": response.message.content or "",
                "sql": ev.sql,
                "status": "answer",
                "reason": ev.reason,
            }
        )


ensure_db()
workflow = FilmsSQLWorkflow(timeout=60, verbose=False)

# Built-in MindzEval helper (for NLSQLTableQueryEngine, pass `llamaindex_adapter(query_engine)`)
answer = llamaindex_adapter(
    workflow,
    start_event_factory=lambda question, history, params: AskEvent(
        messages=[(m["role"], m["content"]) for m in history] + [("user", question)],
        model=params.get("model"),
    ),
)


if __name__ == "__main__":
    ensure_db()
    print(f"created {DB_PATH}")
