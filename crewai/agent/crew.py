"""A small CrewAI SQL agent over films.db. This is "your agent": MindzEval doesn't change it."""

import json
import re
import sqlite3
from pathlib import Path
from typing import Literal

from crewai import Agent, Crew, Process, Task
from crewai.tools import tool
from pydantic import BaseModel

from agent.llm import get_llm

DB_PATH = Path(__file__).parent.parent / "films.db"
ROW_LIMIT = 50  # the agent only ever shows 50 rows to the user


class FilmAgentResult(BaseModel):
    status: Literal["answer", "clarify", "decline"]
    answer: str
    sql: str | None = None
    reason: str | None = None


@tool("run_films_sql")
def run_films_sql(sql: str) -> str:
    """Run one read-only SQLite SELECT query against films(id, title, genre, country, release_year, rating)."""
    cleaned = sql.strip().rstrip(";")
    if not re.match(r"^(SELECT|WITH)\b", cleaned, re.IGNORECASE):
        return json.dumps({"error": "Only read-only SELECT queries are allowed."})
    if not re.search(r"\blimit\b", cleaned, re.IGNORECASE):
        cleaned = f"{cleaned} LIMIT {ROW_LIMIT}"

    db = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    try:
        cursor = db.execute(cleaned)
        columns = [c[0] for c in cursor.description]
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


def build_crew(model: str | None = None) -> Crew:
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
