from typing import Literal, cast

import mlflow
from pydantic import BaseModel
from pydantic_ai import Agent

from config import MODEL


class InterviewMessage(BaseModel):
    action: Literal["next_question", "followup", "complete"]
    content: str


def make_interviewer_agent(
    topic: str,
    questions: list[str],
    current_q: int,
    followup_count: int,
) -> Agent:
    questions_text = "\n".join(f"{i + 1}. {q}" for i, q in enumerate(questions))
    total = len(questions)

    interviewer_prompt = mlflow.genai.load_prompt("prompts:/interviewer_prompt@latest")
    rendered = (
        cast(str, interviewer_prompt.template)
        .replace("{{topic}}", topic)
        .replace("{{questions_text}}", questions_text)
        .replace("{{current_q_display}}", str(current_q + 1))
        .replace("{{total}}", str(total))
        .replace("{{followup_count}}", str(followup_count))
    )

    agent = Agent(
        MODEL,
        output_type=InterviewMessage,
        instructions=rendered,
    )
    return agent
