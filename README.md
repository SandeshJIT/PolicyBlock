# PolicyBlock

Case study prototype: when an immigration policy changes, identify who is affected, who isn't, and who can't be determined yet, and draft alerts for a human to approve. Synthetic data only. Not legal advice.

## Requirements

- [uv](https://docs.astral.sh/uv/) (Python 3.11+ is fetched by uv if needed)
- Node.js 20+ and npm

## Setup

```bash
cd backend && uv sync
```

```bash
cd frontend && npm install
```

## Run

Backend (terminal 1):

```bash
cd backend && uv run uvicorn api.main:app --reload
```

The API is at http://127.0.0.1:8000. Interactive docs are at http://127.0.0.1:8000/docs.

Frontend (terminal 2):

```bash
cd frontend && npm run dev
```

Open http://localhost:5173. The Vite dev server forwards `/api` requests to the backend.

## Test

```bash
cd backend && uv run pytest
```

## Layout

```
backend/
  api/              FastAPI app (HTTP layer only)
  core/             deterministic logic, no FastAPI or UI imports
  ai/               LLM calls, no FastAPI or UI imports
  data/
    policies/       sample policy documents (synthetic)
    expected_rules/ hand-written rules, used to check extraction
    cache/          cached LLM responses
  tests/
frontend/           Vite + React UI
docs/               write-up, time log, AI usage notes
```
