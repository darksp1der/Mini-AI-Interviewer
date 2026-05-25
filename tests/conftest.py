import sys
from unittest.mock import MagicMock

# Mock mlflow before any project imports — no mlflow functionality is under test
mlflow_mock = MagicMock()
sys.modules["mlflow"] = mlflow_mock
sys.modules["mlflow.genai"] = mlflow_mock.genai

# Mock voyageai so demo_data/demo.py can be imported without an API key
sys.modules["voyageai"] = MagicMock()
