import datetime

import yake
from fastapi import APIRouter, HTTPException

from agents.analyst import generate_summary
from routers.deps import decode_token
from storage.redis_client import (
    get_all_interviews,
    get_all_reports,
    get_interview,
    get_report,
    save_report,
)

router = APIRouter()


@router.post("/report")
async def generate_report(token: str):
    session_id = decode_token(token)["session_id"]
    interview = await get_interview(session_id)
    if not interview:
        raise HTTPException(404, "No completed interview found for this session")
    existing = await get_report(session_id)
    if existing:
        return existing
    summary = await generate_summary(interview["topic"], interview["qa_pairs"])
    report = {
        "session_id": session_id,
        "topic": interview["topic"],
        "completed_at": datetime.datetime.now(datetime.UTC).isoformat(),
        **summary.model_dump(),
    }
    await save_report(session_id, report)
    return report


@router.get("/reports")
async def list_reports():
    return await get_all_reports()


@router.get("/analysis")
async def run_analysis():
    interviews = await get_all_interviews()
    if not interviews:
        return {"total_interviews": 0, "sentiment_distribution": {}, "keywords": []}

    all_answers = [
        pair["answer"] for iv in interviews for pair in iv.get("qa_pairs", [])
    ]
    combined_text = " ".join(all_answers)
    combined_lower = combined_text.lower()

    kw_extractor = yake.KeywordExtractor(lan="en", n=2, dedupLim=0.7, top=20)
    raw_keywords = kw_extractor.extract_keywords(combined_text)
    max_score = max(score for _, score in raw_keywords) if raw_keywords else 1
    keywords = sorted(
        [
            {
                "keyword": kw,
                "relevance": round(1 - score / max_score, 4),
                "frequency": combined_lower.count(kw.lower()),
            }
            for kw, score in raw_keywords
        ],
        key=lambda x: x["relevance"],
        reverse=True,
    )

    reports = await get_all_reports()
    sentiment_dist = {"positive": 0, "neutral": 0, "negative": 0, "mixed": 0}
    for rep in reports:
        s = rep.get("sentiment", "neutral")
        sentiment_dist[s] = sentiment_dist.get(s, 0) + 1

    return {
        "total_interviews": len(interviews),
        "sentiment_distribution": sentiment_dist,
        "keywords": keywords,
    }
