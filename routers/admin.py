import ast
import os
from pathlib import Path

from fastapi import APIRouter, HTTPException

from agents.planner import generate_interview_questions, refine_questions
from routers.deps import decode_token
from storage.redis_client import (
    append_message,
    get_history,
    get_saved_topics,
    save_final_questions,
)

router = APIRouter()


@router.get("/topics")
async def topics():
    path = Path(os.getenv("DATA_DIR", "")) / "context"
    return {
        f.name.split(".")[0].replace("_", " "): f.name
        for f in sorted(path.iterdir())
    }


@router.post("/generate")
async def generate_questions(token: str, topic: str, topic_file: str):
    session_id = decode_token(token)["session_id"]
    questions = await generate_interview_questions(topic_file, topic)
    await append_message(session_id, "assistant", str(questions.questions))
    return questions


@router.post("/chat")
async def chat(token: str, message: str):
    session_id = decode_token(token)["session_id"]
    history = await get_history(session_id)
    await append_message(session_id, "user", message)
    questions = await refine_questions(message, history)
    await append_message(session_id, "assistant", str(questions.questions))
    return questions


@router.post("/save")
async def save(token: str, topic: str):
    session_id = decode_token(token)["session_id"]
    history = await get_history(session_id)
    last_assistant = next(
        (m["content"] for m in reversed(history) if m["role"] == "assistant"),
        None,
    )
    if not last_assistant:
        raise HTTPException(400, "No questions to save")
    assert isinstance(last_assistant, str)
    questions = ast.literal_eval(last_assistant)
    await save_final_questions(topic, questions)
    return {"saved": True, "topic": topic, "questions": questions}


@router.get("/interview/topics")
async def interview_topics():
    return sorted(await get_saved_topics())
