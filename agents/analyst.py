from typing import Literal

import mlflow
from pydantic import BaseModel
from pydantic_ai import Agent

from config import IS_EXPERIMENT, MODEL


class InterviewSummary(BaseModel):
    summary: str
    themes: list[str]
    key_points: list[str]
    sentiment: Literal["positive", "neutral", "negative", "mixed"]


async def generate_summary(topic: str, qa_pairs: list[dict]) -> InterviewSummary:
    qa_text = "\n\n".join(f"Q: {p['question']}\nA: {p['answer']}" for p in qa_pairs)
    analyst_prompt = mlflow.genai.load_prompt("prompts:/analyst_prompt@latest")
    agent = Agent(
        MODEL,
        output_type=InterviewSummary,
        instructions=analyst_prompt.template,
    )
    user_prompt = f"Topic: {topic}\n\n{qa_text}"

    if IS_EXPERIMENT:
        with mlflow.start_run():
            mlflow.log_param("topic", topic)
            mlflow.log_param("prompt_version", analyst_prompt.version)
            result = await agent.run(user_prompt)
    else:
        result = await agent.run(user_prompt)

    return result.output
