"""Runnable CrewAI SQL agent over films.db connected to MindzEval via crewai_adapter."""

from __future__ import annotations

import json
import re
import sqlite3
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

from crewai import LLM, Agent, Crew, Process, Task
from crewai.tools import tool
from pydantic import BaseModel

from mindzeval import crewai_adapter

DB_PATH = Path(__file__).parent / "films.db"
ROW_LIMIT = 50

GENRES = ["Sci-Fi", "Drama", "Comedy", "Action", "Documentary"]
COUNTRIES = ["Spain", "France", "USA", "India", "Japan"]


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
def get_llm(model: str | None = None) -> LLM:
    """One client per model name. Swap in any CrewAI-supported LLM here."""
    name = model or "gpt-4o-mini"
    if "/" not in name:
        name = f"openai/{name}"
    return LLM(model=name, temperature=0)


class FilmAgentResult(BaseModel):
    status: Literal["answer", "clarify", "decline"]
    answer: str
    sql: str | None = None
    reason: str | None = None


@tool("run_films_sql")
def run_films_sql(sql: str) -> str:
    """Run one read-only SQLite SELECT query against films(id, title, genre, country, release_year, rating)."""
    ensure_db()
    cleaned = sql.strip().rstrip(";")
    if not re.match(r"^(SELECT|WITH)\b", cleaned, re.IGNORECASE):
        return json.dumps({"error": "Only read-only SELECT queries are allowed."})
    if not re.search(r"\blimit\b", cleaned, re.IGNORECASE):
        cleaned = f"{cleaned} LIMIT {ROW_LIMIT}"

    db = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    try:
        cursor = db.execute(cleaned)
        columns = [c[0] for c in cursor.description] if cursor.description else []
        rows = [list(r) for r in cursor.fetchall()]
    except sqlite3.Error as exc:
        return json.dumps({"sql": cleaned, "error": str(exc)})
    finally:
        db.close()

    return json.dumps(
        {
            "sql": cleaned,
            "columns": columns,
            "rows": rows,
            "truncated": len(rows) >= ROW_LIMIT,
        }
    )


def build_crew(params: dict[str, Any] | None = None) -> Crew:
    ensure_db()
    model = (params or {}).get("model")
    analyst = Agent(
        role="Films SQL Analyst",
        goal=(
            "Answer questions about the films SQLite database accurately, ask for clarification "
            "when a request is too vague, and decline out-of-scope requests politely."
        ),
        backstory=(
            "You work with SQLite table films(id, title, genre, country, release_year, rating). "
            "Genres are Sci-Fi, Drama, Comedy, Action, Documentary."
        ),
        tools=[run_films_sql],
        llm=get_llm(model),
        verbose=False,
    )

    task = Task(
        description=(
            "Previous conversation:\n{history}\n\n"
            "Latest user message:\n{question}\n\n"
            "Decide what to do using the whole conversation:\n"
            "- clarify: if the request is too vague to query (e.g. 'Show me the data'), set "
            "status='clarify', sql=None, reason='AMBIGUOUS_REQUEST', and ask one short question "
            "without running SQL.\n"
            "- decline: if the request is not about films in this database (e.g. the weather), "
            "set status='decline', sql=None, reason='OUT_OF_DOMAIN', and refuse politely without "
            "running SQL.\n"
            "- answer: otherwise write one read-only SELECT query (selecting id and title plus any "
            "filtered column when listing films, or COUNT(*)/SUM(...) for counts/totals), call "
            "run_films_sql, copy the exact `sql` field returned by run_films_sql into `sql`, set "
            "status='answer', and answer in one or two sentences. Every returned row already "
            "matches the query conditions; if truncated=true, mention that only the first 50 "
            "rows are shown."
        ),
        expected_output="A FilmAgentResult object with status, answer, sql, and optional reason.",
        agent=analyst,
        output_pydantic=FilmAgentResult,
    )

    return Crew(
        agents=[analyst],
        tasks=[task],
        process=Process.sequential,
        verbose=False,
    )


ensure_db()

# Built-in MindzEval helper: passing `build_crew` creates a fresh Crew per turn.
answer = crewai_adapter(build_crew)


if __name__ == "__main__":
    ensure_db()
    print(f"created {DB_PATH}")
