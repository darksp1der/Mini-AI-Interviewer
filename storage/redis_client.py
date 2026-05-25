import json
import os

import redis.asyncio as redis


def _make_redis(db: int = 0) -> redis.Redis:
    return redis.Redis(
        host=os.getenv("REDIS_HOST", "localhost"),
        port=int(os.getenv("REDIS_PORT", "6379")),
        db=db,
        decode_responses=True,
    )


r = _make_redis(0)
r_final = _make_redis(1)
r_interview = _make_redis(2)
r_reports = _make_redis(3)


async def get_history(session_id: str) -> list:
    data = await r.get(session_id)
    return json.loads(data) if data else []


async def save_history(session_id: str, messages: list, ttl: int = 3600):
    await r.set(session_id, json.dumps(messages), ex=ttl)


async def append_message(session_id: str, role: str, content: str):
    history = await get_history(session_id)
    history.append({"role": role, "content": content})
    await save_history(session_id, history)


async def save_final_questions(topic: str, questions: list[str]) -> None:
    await r_final.set(topic, json.dumps({"topic": topic, "questions": questions}))


async def get_final_questions(topic: str) -> dict | None:
    data = await r_final.get(topic)
    return json.loads(data) if data else None


async def get_saved_topics() -> list[str]:
    return await r_final.keys("*")


async def save_interview(session_id: str, topic: str, qa_pairs: list[dict]) -> None:
    await r_interview.set(
        f"interview:{session_id}",
        json.dumps({"topic": topic, "qa_pairs": qa_pairs}),
    )


async def get_interview(session_id: str) -> dict | None:
    data = await r_interview.get(f"interview:{session_id}")
    return json.loads(data) if data else None


async def save_interview_state(
    session_id: str, current_q: int, followup_count: int
) -> None:
    await r_interview.set(
        f"state:{session_id}",
        json.dumps({"current_q": current_q, "followup_count": followup_count}),
    )


async def get_interview_state(session_id: str) -> dict:
    data = await r_interview.get(f"state:{session_id}")
    return json.loads(data) if data else {"current_q": 0, "followup_count": 0}


async def get_all_interviews() -> list[dict]:
    keys = await r_interview.keys("interview:*")
    if not keys:
        return []
    values = await r_interview.mget(keys)
    return [json.loads(v) for v in values if v]


async def save_report(session_id: str, report: dict) -> None:
    await r_reports.set(f"report:{session_id}", json.dumps(report))


async def get_report(session_id: str) -> dict | None:
    data = await r_reports.get(f"report:{session_id}")
    return json.loads(data) if data else None


async def get_all_reports() -> list[dict]:
    keys = await r_reports.keys("report:*")
    if not keys:
        return []
    values = await r_reports.mget(keys)
    return [json.loads(v) for v in values if v]
