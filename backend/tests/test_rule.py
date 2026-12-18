from datetime import date

import pytest
from pydantic import ValidationError

from core.rule import Rule


def first_condition(rule: dict) -> dict:
    return rule["applies_if"][0]["conditions"][0]


def two_years_condition(rule: dict) -> dict:
    return rule["applies_if"][0]["conditions"][1]


def test_sample_rule_is_valid(rule_data):
    rule = Rule.model_validate(rule_data)
    assert rule.effective_date == date(2027, 3, 1)
    assert rule.deadline == date(2027, 6, 30)
    assert two_years_condition(rule.model_dump())["ambiguous"] is True


def test_unknown_fact_fails_with_a_readable_message(rule_data):
    first_condition(rule_data)["fact"] = "years_in_usa"
    with pytest.raises(ValidationError, match="unknown fact 'years_in_usa'.*Known facts"):
        Rule.model_validate(rule_data)


def test_invalid_operator_fails(rule_data):
    first_condition(rule_data)["op"] = "greater_than"
    with pytest.raises(ValidationError, match="op"):
        Rule.model_validate(rule_data)


@pytest.mark.parametrize("quote", [None, "", "   "])
def test_condition_without_a_quote_fails(rule_data, quote):
    if quote is None:
        del first_condition(rule_data)["quote"]
    else:
        first_condition(rule_data)["quote"] = quote
    with pytest.raises(ValidationError, match="quote"):
        Rule.model_validate(rule_data)


@pytest.mark.parametrize("change, message", [
    ({"assumption": None}, "assumption"),
    ({"candidate_facts": ["years_in_us_since_last_entry"]}, "at least two"),
    ({"fact": "status_held_on"}, "one of its candidate_facts"),
])
def test_ambiguous_condition_needs_candidates_and_an_assumption(rule_data, change, message):
    two_years_condition(rule_data).update(change)
    with pytest.raises(ValidationError, match=message):
        Rule.model_validate(rule_data)


def test_conditions_start_unapproved(rule_data):
    rule = Rule(**rule_data)
    assert len(rule.unapproved_conditions()) == 3


def test_a_rule_with_every_condition_approved_has_none_unapproved(rule_data):
    for part in ("applies_if", "exceptions"):
        for block in rule_data[part]:
            for condition in block["conditions"]:
                condition["manually_approved"] = True
    assert Rule(**rule_data).unapproved_conditions() == []
