"""PolicyBlock API: thin endpoints over core/ and ai/.

Flow: pick or paste a policy -> /api/extract drafts a rule -> the admin approves
every condition -> /api/evaluate checks the synthetic profiles and saves the run.
When the React app has been built (as on Render), it is served at / too.
"""

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from ai.extraction import (
    ExtractionError,
    ExtractionResult,
    NotAPolicyError,
    PolicyTooLongError,
    extract_rule,
)
from ai.llm import LLMError, RateLimitError
from core.profile import load_profiles
from core.rule import Rule
from core.rule_engine import evaluate_all
from core.run_store import Run, RunNotFoundError, run_store
from core.sample_policies import SamplePolicy, load_sample_policies

FRONTEND_BUILD = Path(__file__).resolve().parents[2] / "frontend" / "dist"

app = FastAPI(title="PolicyBlock API", version="0.1.0")


class ExtractRequest(BaseModel):
    text: str


class EvaluateRequest(BaseModel):
    rule: Rule


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/api/samples")
def samples() -> list[SamplePolicy]:
    return load_sample_policies()


@app.post("/api/extract")
def extract(request: ExtractRequest) -> ExtractionResult:
    try:
        return extract_rule(request.text)
    except (NotAPolicyError, PolicyTooLongError) as error:
        raise HTTPException(422, str(error)) from None
    except RateLimitError as error:
        raise HTTPException(429, str(error)) from None
    except (LLMError, ExtractionError) as error:
        raise HTTPException(502, str(error)) from None


@app.post("/api/evaluate")
def evaluate(request: EvaluateRequest) -> Run:
    unapproved = request.rule.unapproved_conditions()
    if unapproved:
        raise HTTPException(
            422, f"{len(unapproved)} conditions are not approved. Approve or remove each one first."
        )
    result = evaluate_all(request.rule, load_profiles())
    return run_store.save(request.rule, result)


@app.get("/api/runs/{run_id}")
def get_run(run_id: str) -> Run:
    try:
        return run_store.get(run_id)
    except RunNotFoundError as error:
        raise HTTPException(404, str(error)) from None


def serve_frontend(app: FastAPI, build_dir: Path) -> None:
    """Serve the React build at /, so one service hosts the dashboard and the API.

    Mounted after the API routes, so /api/... still reaches them. Skipped when the
    frontend hasn't been built, as in local development (Vite serves it there).
    """
    if build_dir.is_dir():
        app.mount("/", StaticFiles(directory=build_dir, html=True), name="frontend")


serve_frontend(app, FRONTEND_BUILD)
