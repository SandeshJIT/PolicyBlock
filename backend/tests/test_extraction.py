import json

import pytest

from ai.extraction import ExtractionError, NotAPolicyError, build_prompt, extract_rule

POLICY_TEXT = "Policy Notice. This notice takes effect on March 1, 2027. ..."


def good_reply(rule_data: dict) -> str:
    return json.dumps({"is_policy": True, "reason": "A policy notice.", "rule": rule_data, "unmapped": []})


class FakeModel:
    """Stands in for the real model: returns the given replies in order and records each prompt."""

    def __init__(self, *replies: str):
        self.replies = list(replies)
        self.prompts: list[str] = []

    def __call__(self, prompt: str) -> str:
        self.prompts.append(prompt)
        return self.replies.pop(0)


def test_prompt_contains_the_policy_and_every_fact():
    prompt = build_prompt(POLICY_TEXT)
    assert POLICY_TEXT in prompt
    for name in ["status_held_on", "years_in_us_since_last_entry", "has_petition_with_form_and_result"]:
        assert name in prompt


def test_prompt_says_how_to_check_a_true_or_false_fact():
    prompt = build_prompt(POLICY_TEXT)
    assert '"exists" only checks that the fact has a value' in prompt
    assert 'For a fact that returns true or false, use "eq" with true or false' in prompt


def test_a_good_reply_is_parsed_into_a_rule(rule_data, tmp_path):
    model = FakeModel(good_reply(rule_data))
    result = extract_rule(POLICY_TEXT, complete=model, cache_dir=tmp_path)
    assert result.rule.deadline.isoformat() == "2027-06-30"
    assert result.source == "live"
    assert len(model.prompts) == 1


def test_a_bad_reply_is_retried_once_with_the_error(rule_data, tmp_path):
    model = FakeModel("not json at all", good_reply(rule_data))
    result = extract_rule(POLICY_TEXT, complete=model, cache_dir=tmp_path)
    assert result.rule.effective_date.isoformat() == "2027-03-01"
    assert len(model.prompts) == 2
    assert "previous reply was invalid" in model.prompts[1]


def test_two_bad_replies_raise_a_readable_error(rule_data, tmp_path):
    rule_data["applies_if"][0]["conditions"][0]["fact"] = "years_in_usa"  # valid JSON, unknown fact
    model = FakeModel("not json at all", good_reply(rule_data))
    with pytest.raises(ExtractionError, match="invalid output twice"):
        extract_rule(POLICY_TEXT, complete=model, cache_dir=tmp_path)


def test_a_non_policy_document_is_rejected_with_the_reason(tmp_path):
    reply = json.dumps({"is_policy": False, "reason": "This is a recipe.", "rule": None, "unmapped": []})
    with pytest.raises(NotAPolicyError, match="This is a recipe."):
        extract_rule("Mix flour and eggs...", complete=FakeModel(reply), cache_dir=tmp_path)


def test_a_second_identical_call_uses_the_cache(rule_data, tmp_path):
    extract_rule(POLICY_TEXT, complete=FakeModel(good_reply(rule_data)), cache_dir=tmp_path)
    model = FakeModel()  # no replies: calling it would fail
    result = extract_rule(POLICY_TEXT, complete=model, cache_dir=tmp_path)
    assert result.source == "cached"
    assert model.prompts == []


def test_an_oversized_policy_is_refused_before_calling_the_model(tmp_path):
    model = FakeModel()
    with pytest.raises(ExtractionError, match="too long"):
        extract_rule("x" * 100_000, complete=model, cache_dir=tmp_path)
    assert model.prompts == []


def test_the_model_cannot_approve_its_own_conditions(rule_data, tmp_path):
    rule_data["applies_if"][0]["conditions"][0]["manually_approved"] = True
    result = extract_rule(POLICY_TEXT, complete=FakeModel(good_reply(rule_data)), cache_dir=tmp_path)
    assert len(result.rule.unapproved_conditions()) == 3


def test_prompt_says_plain_years_in_the_us_wording_is_ambiguous():
    prompt = build_prompt(POLICY_TEXT)
    assert 'Only if the policy says neither (just "in the US for N years"), mark the condition ambiguous' in prompt
