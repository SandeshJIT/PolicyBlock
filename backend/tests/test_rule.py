from datetime import date

import pytest
from pydantic import ValidationError

from core.rule import Rule

TWO_YEARS_QUOTE = "has been in the United States for two years as of the effective date of this notice"


def sample_rule() -> dict:
    """The rule for the synthetic OPT notice, as the AI would send it (plain JSON-like data)."""
    return {
        "effective_date": "2027-03-01",
        "effective_date_quote": "This notice takes effect on March 1, 2027.",
        "deadline": "2027-06-30",
        "deadline_quote": "no later than June 30, 2027",
        "action": "Submit an employment verification to your Designated School Official.",
        "action_quote": "must submit an employment verification to their Designated School Official",
        "applies_if": [
            {"conditions": [
                {
                    "fact": "status_held_on",
                    "op": "in",
                    "value": ["F-1 OPT", "F-1 STEM OPT"],
                    "quote": "currently holds F-1 OPT status or F-1 STEM OPT status",
                },
                {
                    "fact": "years_in_us_since_last_entry",
                    "op": "gte",
                    "value": 2,
                    "quote": TWO_YEARS_QUOTE,
                    "ambiguous": True,
                    "candidate_facts": [
                        "years_in_us_since_last_entry",
                        "total_years_in_us_across_all_stays",
                    ],
                    "assumption": "Read 'two years' as continuous; it could also mean total time across stays.",
                },
            ]},
        ],
        "except_if": [
            {"conditions": [
                {
                    "fact": "has_petition_with_form_and_result",
                    "args": {"form": "I-129", "results": ["pending", "approved"]},
                    "op": "eq",
                    "value": True,
                    "quote": "has a Form I-129 petition that is pending or approved",
                },
            ]},
        ],
    }


def first_condition(rule: dict) -> dict:
    return rule["applies_if"][0]["conditions"][0]


def two_years_condition(rule: dict) -> dict:
    return rule["applies_if"][0]["conditions"][1]


def test_sample_rule_is_valid():
    rule = Rule.model_validate(sample_rule())
    assert rule.effective_date == date(2027, 3, 1)
    assert rule.deadline == date(2027, 6, 30)
    assert two_years_condition(rule.model_dump())["ambiguous"] is True


def test_unknown_fact_fails_with_a_readable_message():
    rule = sample_rule()
    first_condition(rule)["fact"] = "years_in_usa"
    with pytest.raises(ValidationError, match="unknown fact 'years_in_usa'.*Known facts"):
        Rule.model_validate(rule)


def test_invalid_operator_fails():
    rule = sample_rule()
    first_condition(rule)["op"] = "greater_than"
    with pytest.raises(ValidationError, match="op"):
        Rule.model_validate(rule)


@pytest.mark.parametrize("quote", [None, "", "   "])
def test_condition_without_a_quote_fails(quote):
    rule = sample_rule()
    if quote is None:
        del first_condition(rule)["quote"]
    else:
        first_condition(rule)["quote"] = quote
    with pytest.raises(ValidationError, match="quote"):
        Rule.model_validate(rule)


@pytest.mark.parametrize("change, message", [
    ({"assumption": None}, "assumption"),
    ({"candidate_facts": ["years_in_us_since_last_entry"]}, "at least two"),
    ({"fact": "status_held_on"}, "one of its candidate_facts"),
])
def test_ambiguous_condition_needs_candidates_and_an_assumption(change, message):
    rule = sample_rule()
    two_years_condition(rule).update(change)
    with pytest.raises(ValidationError, match=message):
        Rule.model_validate(rule)
