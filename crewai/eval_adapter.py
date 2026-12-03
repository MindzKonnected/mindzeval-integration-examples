"""The only new code: translate between MindzEval and the CrewAI crew."""

from agent.crew import build_crew


def answer(question, history, params):
    # MindzEval sends earlier turns of the same case in `history`.
    history_text = (
        "\n".join(f"{m['role']}: {m['content']}" for m in history)
        or "(no prior turns)"
    )
    output = build_crew(model=params.get("model")).kickoff(
        inputs={"history": history_text, "question": question}
    )
    data = output.json_dict or (
        output.pydantic.model_dump() if getattr(output, "pydantic", None) else {}
    )
    return {
        "answer": data.get("answer") or output.raw,
        "sql": data.get("sql"),
        "status": data.get("status", "answer"),  # answer | clarify | decline
        "reason": data.get("reason"),
    }
