"""Runnable LangChain SQL agent over films.db connected to MindzEval via langchain_sql_adapter."""

from __future__ import annotations

import sqlite3
from functools import lru_cache
from pathlib import Path
from typing import Any

from langchain_community.agent_toolkits import create_sql_agent
from langchain_community.utilities import SQLDatabase
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_openai import ChatOpenAI
from sqlalchemy import create_engine

from mindzeval import langchain_sql_adapter

DB_PATH = Path(__file__).parent / "films.db"
ROW_LIMIT = 50

GENRES = ["Sci-Fi", "Drama", "Comedy", "Action", "Documentary"]
COUNTRIES = ["Spain", "France", "USA", "India", "Japan"]

AGENT_PREFIX = f"""You answer questions about a films SQLite database.
Table: films(id, title, genre, country, release_year, rating)
Genres: Sci-Fi, Drama, Comedy, Action, Documentary.

Rules:
1. If the user's request is too vague to query (for example "Show me the data"), do NOT run SQL;
   start your response with `[CLARIFY]` followed by one short clarifying question.
2. If the user's request is not about films (for example the weather), do NOT run SQL;
   start your response with `[DECLINE]` followed by a short polite refusal.
3. Otherwise inspect/query `films` using read-only SELECT SQL via `sql_db_query`.
   Limit non-aggregate lists to {ROW_LIMIT} rows (`LIMIT {ROW_LIMIT}`), and mention if truncated."""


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
def _get_adapter(model: str = "gpt-4o-mini"):
    ensure_db()
    engine = create_engine(f"sqlite:///file:{DB_PATH}?mode=ro&uri=true")
    sql_db = SQLDatabase(engine=engine)
    llm = ChatOpenAI(model=model, temperature=0, use_responses_api=False)
    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", AGENT_PREFIX),
            ("human", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad"),
        ]
    )
    sql_agent = create_sql_agent(
        llm=llm,
        db=sql_db,
        agent_type="tool-calling",
        top_k=ROW_LIMIT,
        max_iterations=8,
        prompt=prompt,
        verbose=False,
        agent_executor_kwargs={"return_intermediate_steps": True},
    )
    return langchain_sql_adapter(sql_agent)


async def answer(question: str, history: list[dict[str, str]], params: dict[str, Any]) -> dict[str, Any]:
    """MindzEval entrypoint using built-in ``langchain_sql_adapter`` plus behavior tags."""
    model = str(params.get("model") or "gpt-4o-mini")
    res = await _get_adapter(model)(question=question, history=history, params=params)
    text = res.get("answer", "")
    if text.startswith("[CLARIFY]"):
        return {
            "answer": text.removeprefix("[CLARIFY]").strip(),
            "status": "clarify",
            "reason": "AMBIGUOUS_REQUEST",
        }
    if text.startswith("[DECLINE]"):
        return {
            "answer": text.removeprefix("[DECLINE]").strip(),
            "status": "decline",
            "reason": "OUT_OF_DOMAIN",
        }
    return res


if __name__ == "__main__":
    ensure_db()
    print(f"created {DB_PATH}")
