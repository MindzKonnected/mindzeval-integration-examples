from functools import lru_cache

from llama_index.llms.openai import OpenAI


@lru_cache
def get_llm(model: str | None = None) -> OpenAI:
    """One client per model name. Swap in any LlamaIndex LLM here."""
    return OpenAI(model=model or "gpt-4o-mini", temperature=0)
