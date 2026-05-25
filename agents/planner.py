import os
from pathlib import Path

import mlflow
from pydantic import BaseModel
from pydantic_ai import Agent

from config import IS_EXPERIMENT, MODEL

TOPICS_BASE_PATH = Path(os.getenv("DATA_DIR", "")) / "context"


class InterviewQuestions(BaseModel):
    questions: list[str]


async def generate_interview_questions(
    topic_file: str, topic: str
) -> InterviewQuestions:
    with open(TOPICS_BASE_PATH / topic_file) as f:
        topic_context = f.read()

    planner_prompt = mlflow.genai.load_prompt("prompts:/planner_prompt@latest")
    agent = Agent(
        MODEL,
        output_type=InterviewQuestions,
        instructions=planner_prompt.template,
    )
    user_prompt = f"Topic: {topic}\n\nContext:\n{topic_context}"

    if IS_EXPERIMENT:
        with mlflow.start_run():
            mlflow.log_param("topic", topic)
            mlflow.log_param("prompt_version", planner_prompt.version)
            result = await agent.run(user_prompt)
            mlflow.log_param("question_count", len(result.output.questions))
    else:
        result = await agent.run(user_prompt)

    return result.output


async def refine_questions(message: str, history: list) -> InterviewQuestions:
    history_text = "\n".join(
        f"{m['role'].capitalize()}: {m['content']}" for m in history
    )
    refine_prompt = mlflow.genai.load_prompt("prompts:/refine_prompt@latest")
    agent = Agent(
        MODEL,
        output_type=InterviewQuestions,
        instructions=refine_prompt.template,
    )
    user_prompt = (
        f"Previous conversation:\n{history_text}\n\n"
        f"Feedback: {message}\n\n"
        f"Update the questions based on this feedback."
    )

    if IS_EXPERIMENT:
        with mlflow.start_run():
            mlflow.log_param("feedback", message[:250])
            result = await agent.run(user_prompt)
            mlflow.log_param("question_count", len(result.output.questions))
    else:
        result = await agent.run(user_prompt)

    return result.output
