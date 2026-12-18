"""Run store: keeps each batch run's result in memory so the API can return it later.

A run is one rule checked against a list of profiles. Runs are kept in a
dictionary and are lost when the server restarts, which is fine for a demo.
"""

from datetime import datetime, timezone
from uuid import uuid4

from pydantic import BaseModel

from core.rule import Rule
from core.rule_engine import BatchResult


class RunNotFoundError(LookupError):
    """get() was given a run id that isn't stored."""


class Run(BaseModel):
    run_id: str
    created_at: datetime
    rule: Rule  # the approved rule this run used
    result: BatchResult


class RunStore:
    def __init__(self):
        self.runs: dict[str, Run] = {}  # run_id -> Run

    def save(self, rule: Rule, result: BatchResult) -> Run:
        run = Run(
            run_id=uuid4().hex,
            created_at=datetime.now(timezone.utc),
            rule=rule,
            result=result,
        )
        self.runs[run.run_id] = run
        return run

    def get(self, run_id: str) -> Run:
        if run_id not in self.runs:
            raise RunNotFoundError(f"no run with id '{run_id}'")
        return self.runs[run_id]


# One shared store for the app.
run_store = RunStore()
