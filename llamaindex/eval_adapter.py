"""The only new code: translate between MindzEval and the LlamaIndex workflow."""

from agent.workflow import AskEvent, build_workflow

workflow = build_workflow()  # build once, reuse for every case


async def answer(question, history, params):
    # MindzEval sends earlier turns of the same case in `history`.
    messages = [(m["role"], m["content"]) for m in history] + [("user", question)]
    result = await workflow.run(
        start_event=AskEvent(messages=messages, model=params.get("model"))
    )
    return {
        "answer": result["answer"],
        "sql": result.get("sql"),
        "status": result["status"],  # answer | clarify | decline
        "reason": result.get("reason"),
    }
