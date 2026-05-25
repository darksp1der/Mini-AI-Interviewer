import datetime
import re

from fastapi import APIRouter, HTTPException
from pydantic_ai.messages import ModelRequest, UserPromptPart

from agents.analyst import generate_summary
from agents.interviewer import make_interviewer_agent
from routers.deps import decode_token
from storage.redis_client import (
    append_message,
    get_final_questions,
    get_history,
    get_interview_state,
    save_history,
    save_interview,
    save_interview_state,
    save_report,
)

router = APIRouter()

_LABEL_RE = re.compile(
    r"(?im)^(question\s+\d+(\s+of\s+\d+)?|follow[\s-]?up\s+\d+(\s+of\s+\d+)?)\s*:\s*"
)


def _strip_labels(text: str) -> str:
    return _LABEL_RE.sub("", text).strip()


def _extract_qa_pairs(history: list[dict]) -> list[dict]:
    qa_pairs = []
    pending_question = None
    for msg in history:
        if msg["role"] == "assistant":
            pending_question = msg["content"]
        elif msg["role"] == "user" and pending_question:
            qa_pairs.append({"question": pending_question, "answer": msg["content"]})
            pending_question = None
    return qa_pairs


@router.post("/interview/start")
async def interview_start(token: str, topic: str):
    session_id = decode_token(token)["session_id"]
    data = await get_final_questions(topic)
    if not data:
        raise HTTPException(404, f"No saved questions found for topic: {topic}")
    questions = data["questions"]
    formatted = f"**Question 1 of {len(questions)}:**\n{questions[0]}"
    await save_history(session_id, [{"role": "assistant", "content": formatted}])
    await save_interview_state(session_id, current_q=0, followup_count=0)
    return {"message": formatted, "done": False}


@router.post("/interview/chat")
async def interview_chat(token: str, topic: str, message: str):
    session_id = decode_token(token)["session_id"]
    history = await get_history(session_id)
    data = await get_final_questions(topic)
    if not data:
        raise HTTPException(404, f"No saved questions found for topic: {topic}")

    questions = data["questions"]
    total = len(questions)
    state = await get_interview_state(session_id)
    current_q = state["current_q"]
    followup_count = state["followup_count"]

    async def _finish(user_msg: str | None, closing: str) -> dict:
        if user_msg:
            await append_message(session_id, "user", user_msg)
        await append_message(session_id, "assistant", closing)
        qa_pairs = _extract_qa_pairs(await get_history(session_id))
        if not qa_pairs:
            return {"message": closing, "done": True}
        await save_interview(session_id, topic, qa_pairs)
        summary = await generate_summary(topic, qa_pairs)
        report = {
            "session_id": session_id,
            "topic": topic,
            "completed_at": datetime.datetime.now(datetime.UTC).isoformat(),
            **summary.model_dump(),
        }
        await save_report(session_id, report)
        return {"message": closing, "done": True}

    closing_msg = (
        "Thank you for completing the interview. Your answers have been recorded."
    )

    if message == "[SKIP]":
        current_q += 1
        followup_count = 0
        if current_q >= total:
            return await _finish(None, closing_msg)
        formatted = (
            f"**Question {current_q + 1} of {total}:**\n{questions[current_q]}"
        )
        await save_interview_state(session_id, current_q, followup_count)
        await append_message(session_id, "assistant", formatted)
        return {"message": formatted, "done": False}

    pydantic_history = [
        ModelRequest(parts=[UserPromptPart(content=m["content"])])
        for m in history
        if m["role"] == "user"
    ]
    agent = make_interviewer_agent(topic, questions, current_q, followup_count)
    result = await agent.run(message, message_history=pydantic_history)
    msg = result.output

    if msg.action == "complete":
        return await _finish(message, msg.content)

    if msg.action == "followup" and followup_count < 2:
        followup_count += 1
        content = _strip_labels(msg.content)
        formatted = f"**Follow-up {followup_count} of 2:**\n{content}"
        await save_interview_state(session_id, current_q, followup_count)
    else:
        current_q += 1
        followup_count = 0
        if current_q >= total:
            return await _finish(message, closing_msg)
        formatted = (
            f"**Question {current_q + 1} of {total}:**\n{questions[current_q]}"
        )
        await save_interview_state(session_id, current_q, followup_count)

    await append_message(session_id, "user", message)
    await append_message(session_id, "assistant", formatted)
    return {"message": formatted, "done": False}
