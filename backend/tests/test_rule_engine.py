import pytest

from core.logic import Truth
from core.profile import Status, load_profiles
from core.rule import Rule
from core.rule_engine import Verdict, evaluate, evaluate_all

PROFILES = {profile.person_id: profile for profile in load_profiles()}

# Intended outcomes from data/README.md. People the exception applies to are not affected,
# and "depends on reading" people follow the rule's pick (continuous years).
GOLDEN = {
    **dict.fromkeys(["P01", "P02", "P03", "P04"], Verdict.AFFECTED),
    **dict.fromkeys(["P05", "P06", "P07", "P08"], Verdict.NOT_AFFECTED),
    **dict.fromkeys(["P09", "P10", "P11"], Verdict.NOT_AFFECTED),
    **dict.fromkeys(["P12", "P13", "P14"], Verdict.CANT_TELL),
    **dict.fromkeys(["P15", "P16", "P17", "P18"], Verdict.NOT_AFFECTED),
}


@pytest.fixture
def rule(rule_data) -> Rule:
    return Rule.model_validate(rule_data)


@pytest.mark.parametrize("person_id, verdict", GOLDEN.items())
def test_golden_profiles_get_their_intended_verdict(rule, person_id, verdict):
    assert evaluate(rule, PROFILES[person_id]).verdict is verdict


def test_not_affected_trace_shows_which_condition_failed_and_why(rule):
    finding = evaluate(rule, PROFILES["P05"])
    failed = [line for line in finding.trace if line.result is Truth.FALSE]
    assert len(failed) == 1
    assert failed[0].part == "applies_if"
    assert failed[0].fact == "status_held_on"
    assert failed[0].actual == Status.H1B
    assert failed[0].expected == ["F-1 OPT", "F-1 STEM OPT"]
    assert failed[0].quote == "currently holds F-1 OPT status or F-1 STEM OPT status"


def test_trace_shows_the_exception_that_held(rule):
    finding = evaluate(rule, PROFILES["P10"])
    exception = [line for line in finding.trace if line.part == "exceptions"]
    assert [line.result for line in exception] == [Truth.TRUE]


@pytest.mark.parametrize("person_id, missing", [
    ("P12", ["entries", "exits"]),
    ("P13", ["petitions"]),
    ("P14", ["entries", "exits", "petitions"]),
    ("P01", []),  # only can't-tell findings list missing fields
])
def test_missing_fields_are_listed_for_cant_tell(rule, person_id, missing):
    assert evaluate(rule, PROFILES[person_id]).missing_fields == missing


def test_ambiguous_condition_is_flagged_in_the_trace(rule):
    finding = evaluate(rule, PROFILES["P15"])
    years = next(line for line in finding.trace if line.fact == "years_in_us_since_last_entry")
    assert years.ambiguous is True
    assert "continuous" in years.assumption


def test_evaluate_all_matches_the_outcome_table(rule):
    result = evaluate_all(rule, list(PROFILES.values()))
    assert [finding.person_id for finding in result.findings] == list(PROFILES)
    assert result.counts == {Verdict.AFFECTED: 4, Verdict.NOT_AFFECTED: 11, Verdict.CANT_TELL: 3}


def test_reading_two_years_as_total_time_makes_the_depends_on_reading_group_affected(rule_data):
    two_years = rule_data["applies_if"][0]["conditions"][1]
    two_years["fact"] = "total_years_in_us_across_all_stays"
    result = evaluate_all(Rule.model_validate(rule_data), list(PROFILES.values()))
    affected = [f.person_id for f in result.findings if f.verdict is Verdict.AFFECTED]
    assert affected == ["P01", "P02", "P03", "P04", "P15", "P16", "P17", "P18"]


def test_batch_result_turns_into_plain_json_for_the_api(rule):
    data = evaluate_all(rule, list(PROFILES.values())).model_dump(mode="json")
    assert data["counts"] == {"affected": 4, "not_affected": 11, "cant_tell": 3}
    p13 = data["findings"][12]
    assert p13["verdict"] == "cant_tell"
    assert p13["trace"][-1]["actual"] == "unknown"


def test_finding_includes_the_persons_name(rule):
    assert evaluate(rule, PROFILES["P01"]).name == PROFILES["P01"].name


def test_trace_lines_record_which_group_they_came_from(rule_data):
    second_group = {"conditions": [dict(rule_data["applies_if"][0]["conditions"][0])]}
    rule_data["applies_if"].append(second_group)
    trace = evaluate(Rule(**rule_data), PROFILES["P01"]).trace
    applies_groups = [line.group for line in trace if line.part == "applies_if"]
    exception_groups = [line.group for line in trace if line.part == "exceptions"]
    assert applies_groups == [0, 0, 1]
    assert exception_groups == [0]
