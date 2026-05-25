import os

import mlflow
from dotenv import load_dotenv

load_dotenv()

MODEL = os.getenv("MODEL", "claude-haiku-4-5-20251001")
IS_EXPERIMENT = os.getenv("EXPERIMENT", "false").lower() == "true"

mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", ""))
mlflow.set_experiment(os.getenv("MLFLOW_EXPERIMENT_NAME", "interview_questions"))

if IS_EXPERIMENT:
    mlflow.pydantic_ai.autolog()
