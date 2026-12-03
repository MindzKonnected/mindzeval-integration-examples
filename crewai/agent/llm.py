from functools import lru_cache

from crewai import LLM


@lru_cache
def get_llm(model: str | None = None) -> LLM:
    """One client per model name. Swap in any CrewAI-supported LLM here."""
    name = model or "gpt-4o-mini"
    if "/" not in name:
        name = f"openai/{name}"
    return LLM(model=name, temperature=0)
