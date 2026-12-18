import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import api.main
from ai.extraction import ExtractionError, ExtractionResult, NotAPolicyError, PolicyTooLongError
from ai.llm import LLMError, RateLimitError
from core.rule import Rule

client = TestClient(api.main.app)


def approve_every_condition(rule_data: dict) -> dict:
    for part in ("applies_if", "exceptions"):
        for block in rule_data[part]:
            for condition in block["conditions"]:
                condition["manually_approved"] = True
    return rule_data


def fake_extract_rule(result=None, error=None):
    """Stands in for extract_rule so tests make no model calls."""

    def extract(policy_text: str) -> ExtractionResult:
        if error:
            raise error
        return result

    return extract


def test_samples_lists_the_sample_policy():
    samples = client.get("/api/samples").json()
    sample = next(s for s in samples if s["id"] == "opt_verification_notice")
    assert sample["title"] == "One-Time Employment Verification for Students on Optional Practical Training"
    assert sample["text"].startswith("SYNTHETIC")


def test_extract_returns_the_rule_unmapped_and_source(rule_data, monkeypatch):
    result = ExtractionResult(rule=Rule(**rule_data), unmapped=[], source="cached")
    monkeypatch.setattr(api.main, "extract_rule", fake_extract_rule(result=result))
    body = client.post("/api/extract", json={"text": "Policy Notice ..."}).json()
    assert body["source"] == "cached"
    assert body["unmapped"] == []
    assert body["rule"]["deadline"] == "2027-06-30"


@pytest.mark.parametrize(
    "error, status",
    [
        (NotAPolicyError("This doesn't look like a policy: a recipe."), 422),
        (PolicyTooLongError("The policy is too long."), 422),
        (RateLimitError("Gemini's free-tier rate limit was reached."), 429),
        (LLMError("Gemini call failed (500): boom"), 502),
        (ExtractionError("The model returned invalid output twice."), 502),
    ],
)
def test_extract_errors_come_back_as_readable_messages(error, status, monkeypatch):
    monkeypatch.setattr(api.main, "extract_rule", fake_extract_rule(error=error))
    response = client.post("/api/extract", json={"text": "anything"})
    assert response.status_code == status
    assert response.json()["detail"] == str(error)


def test_evaluate_returns_counts_findings_and_a_run_id(rule_data):
    body = client.post("/api/evaluate", json={"rule": approve_every_condition(rule_data)}).json()
    assert body["result"]["counts"] == {"affected": 4, "not_affected": 11, "cant_tell": 3}
    assert body["result"]["findings"][0]["name"]
    assert body["run_id"]


def test_evaluate_refuses_a_rule_with_unapproved_conditions(rule_data):
    response = client.post("/api/evaluate", json={"rule": rule_data})
    assert response.status_code == 422
    assert "3 conditions are not approved" in response.json()["detail"]


def test_a_saved_run_can_be_fetched_by_its_id(rule_data):
    run_id = client.post("/api/evaluate", json={"rule": approve_every_condition(rule_data)}).json()["run_id"]
    body = client.get(f"/api/runs/{run_id}").json()
    assert body["run_id"] == run_id
    assert body["result"]["counts"]["affected"] == 4


def test_an_unknown_run_id_is_404():
    assert client.get("/api/runs/nope").status_code == 404


def app_with_health_route() -> FastAPI:
    app = FastAPI()
    app.get("/api/health")(lambda: {"status": "ok"})
    return app


def test_serves_the_frontend_build_at_the_root_and_keeps_the_api(tmp_path):
    (tmp_path / "index.html").write_text("<h1>PolicyBlock</h1>")
    app = app_with_health_route()
    api.main.serve_frontend(app, tmp_path)
    client = TestClient(app)

    assert "PolicyBlock" in client.get("/").text
    assert client.get("/api/health").json() == {"status": "ok"}


def test_skips_the_frontend_when_it_has_not_been_built(tmp_path):
    app = app_with_health_route()
    api.main.serve_frontend(app, tmp_path / "missing")

    assert TestClient(app).get("/").status_code == 404
