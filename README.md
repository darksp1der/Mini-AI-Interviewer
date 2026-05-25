# Mini AI Interviewer

A multi-agent AI system that generates structured interview questions, conducts live interviews, and produces analytical reports — all powered by Claude.

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                   Streamlit UI  :8501                │
│         Admin │ Interview │ Analysis tabs            │
└────────────────────────┬────────────────────────────┘
                         │ HTTP
┌────────────────────────▼────────────────────────────┐
│               FastAPI Backend  :8000                 │
│  /topics  /generate  /chat  /save                   │
│  /interview/start  /interview/chat                  │
│  /report  /reports  /analysis                       │
│                                                     │
│  ┌──────────┐  ┌─────────────┐  ┌───────────────┐  │
│  │ Planner  │  │ Interviewer │  │    Analyst    │  │
│  │  Agent   │  │    Agent    │  │    Agent      │  │
│  └──────────┘  └─────────────┘  └───────────────┘  │
│           pydantic-ai + Claude (Anthropic)           │
└──────────┬──────────────────────────┬───────────────┘
           │                          │
┌──────────▼──────────┐  ┌───────────▼───────────────┐
│    Redis  :6379      │  │    MLflow  :5000           │
│  db0 chat history   │  │  prompt registry           │
│  db1 saved topics   │  │  experiment tracking       │
│  db2 interviews     │  │  (SQLite backend)           │
│  db3 reports        │  └───────────────────────────┘
└─────────────────────┘
```

## Quick Start (Docker Compose)

### Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed and running
- An [Anthropic API key](https://console.anthropic.com/)

### 1. Clone and configure

```bash
git clone https://github.com/your-username/mini-ai-interviewer.git
cd mini-ai-interviewer
```

Copy the example environment file and fill in your keys:

```bash
cp .env.example .env
```

Edit `.env`:

```env
ANTHROPIC_API_KEY=sk-ant-...
VOYAGE_API_KEY=pa-...
SECRET=<random 64-char hex string>
```

Generate a secret with:
```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

### 2. Add topic context files

Place `.txt` context files in `data/context/`. File names become topic labels in the UI (underscores become spaces):

```
data/
└── context/
    ├── python_programming.txt
    ├── system_design.txt
    └── machine_learning.txt
```

### 3. Start everything

```bash
docker compose up -d
```

This starts four services in order:

| Step | Service | What it does |
|------|---------|--------------|
| 1 | `redis` | Waits until healthy |
| 2 | `mlflow` | Starts tracking server |
| 3 | `init` | Registers prompts in MLflow, then exits |
| 4 | `backend` | Starts after `init` completes |
| 5 | `frontend` | Starts after backend is healthy |

Open the app at **http://localhost:8501**.
MLflow UI is at **http://localhost:5000**.

### Stopping

```bash
docker compose down          # keep volumes (data persists)
docker compose down -v       # also delete volumes (fresh start)
```

## Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `ANTHROPIC_API_KEY` | Yes | — | Anthropic API key |
| `SECRET` | Yes | — | JWT signing secret (min 32 chars) |
| `MODEL` | No | `claude-haiku-4-5-20251001` | Claude model ID |
| `EXPERIMENT` | No | `false` | Enable MLflow experiment tracking |
| `MLFLOW_TRACKING_URI` | No | `sqlite:///mlflow.db` | MLflow backend URI |
| `DATA_DIR` | No | `./data/` | Path to topic context files |
| `REDIS_HOST` | No | `localhost` | Redis hostname |
| `REDIS_PORT` | No | `6379` | Redis port |
| `VOYAGE_API_KEY` | No | — | Voyage AI key — unused (see below) |
| `VOYAGE_MODEL` | No | `voyage-4` | Voyage AI model — unused (see below) |

> **Note on Voyage AI:** `VOYAGE_API_KEY` and `VOYAGE_MODEL` are not used by the application. Voyage AI (`voyage-4`) was explored during development to see whether a cosine similarity threshold between question and answer vector embeddings could be used to judge answer quality. The approach was dropped because similarities were inconsistent — the same answer would score very differently depending on phrasing — making a reliable threshold impractical.

## Workflow

### Admin tab — create a question set

1. Select a topic from the dropdown (populated from `data/context/`)
2. Click **Generate Questions** — the Planner agent reads the context file and produces 3–5 questions
3. Refine via chat ("make question 2 more technical")
4. Click **Save** to persist the question set to Redis

### Interview tab — run an interview

> After saving a question set in the Admin tab, refresh the page before switching to the Interview tab — the topic list is cached for 60 seconds and only updates on the next page load.

1. Pick a saved topic and click **Start Interview**
2. Answer each question; the Interviewer agent decides whether to ask a follow-up (max 2 per question) or advance
3. Type `[SKIP]` to skip to the next question
4. On completion a report is generated automatically

### Analysis tab — review results

- **Reports**: per-session summaries with themes, key points, and sentiment
- **Aggregate analysis**: keyword frequency across all interviews and sentiment distribution chart

## Local Development

### Setup

```bash
pip install uv
uv sync
```

### Run services

```bash
docker compose up redis mlflow -d
```

Register prompts (first time only):

```bash
uv run python scripts/register_prompts.py
```

Start the backend:

```bash
uv run uvicorn main:app --reload
```

Start the frontend (separate terminal):

```bash
uv run streamlit run frontend/app.py
```

### Tests

```bash
uv run pytest
```

### Linting

```bash
uv run ruff check .
uv run ruff format .
```

## Project Structure

```
mini-ai-interviewer/
├── main.py                  # FastAPI app entry point
├── config.py                # Model, MLflow, experiment settings
├── docker-compose.yml
├── Dockerfile
├── pyproject.toml
│
├── agents/
│   ├── planner.py           # Generates & refines interview questions
│   ├── interviewer.py       # Conducts interviews, manages follow-ups
│   └── analyst.py           # Summarises completed interviews
│
├── routers/
│   ├── deps.py              # JWT auth shared across routers
│   ├── admin.py             # Question generation endpoints
│   ├── interview.py         # Interview session endpoints
│   └── analysis.py          # Reporting and aggregate analysis
│
├── storage/
│   └── redis_client.py      # Async Redis helpers (4 databases)
│
├── frontend/
│   └── app.py               # Streamlit UI
│
├── scripts/
│   └── register_prompts.py  # One-time MLflow prompt registration
│
├── data/
│   └── context/             # Topic context files (.txt)
│
└── tests/
    ├── conftest.py
    ├── test_cosine.py
    ├── test_decode_token.py
    └── test_extract_qa.py
```

## CI/CD

GitHub Actions runs on every push and pull request:

| Job | Trigger | What it does |
|-----|---------|--------------|
| Lint | push / PR | `ruff check` + `ruff format --check` |
| Test | push / PR | `pytest` |
| Docker build | push / PR | Builds image (no push) |
| Docker push | push to `main` | Builds and pushes to GHCR |

The image is published to `ghcr.io/<your-username>/mini-ai-interviewer`.
