from datetime import date

import pytest

from core.facts import list_facts
from core.logic import Truth
from core.profile import Entry, Exit, Petition, PetitionResult, Profile, Status, StatusInterval
from core.profile_facts import (
    has_petition_with_form_and_result,
    status_held_on,
    total_years_in_us_across_all_stays,
    years_in_us_since_last_entry,
)

AS_OF = date(2027, 3, 1)


def make_profile(**fields) -> Profile:
    fields.setdefault("status_history", [])
    return Profile(person_id="T01", name="Test Person", **fields)


def test_the_four_facts_are_registered():
    names = [name for name, _ in list_facts()]
    for name in [
        "status_held_on",
        "years_in_us_since_last_entry",
        "total_years_in_us_across_all_stays",
        "has_petition_with_form_and_result",
    ]:
        assert name in names


def test_status_held_on_gives_the_status_held_that_day_or_none():
    profile = make_profile(status_history=[
        StatusInterval(status=Status.F1, start=date(2024, 8, 20), end=date(2026, 5, 15)),
        StatusInterval(status=Status.F1_OPT, start=date(2026, 6, 1)),
    ])
    assert status_held_on(profile, date(2026, 5, 15)) == Status.F1  # end date is the last day
    assert status_held_on(profile, date(2026, 5, 20)) is None  # between statuses
    assert status_held_on(profile, AS_OF) == Status.F1_OPT


def test_status_held_on_change_of_status_day_gives_the_new_status():
    profile = make_profile(status_history=[
        StatusInterval(status=Status.F1_STEM_OPT, start=date(2024, 6, 1), end=date(2026, 10, 1)),
        StatusInterval(status=Status.H1B, start=date(2026, 10, 1)),
    ])
    assert status_held_on(profile, date(2026, 10, 1)) == Status.H1B


def test_one_stay_gives_the_same_years_since_last_entry_and_total_years():
    profile = make_profile(entries=[Entry(entered_on=date(2025, 3, 1), status=Status.F1)], exits=[])
    assert years_in_us_since_last_entry(profile, AS_OF) == 2.0
    assert total_years_in_us_across_all_stays(profile, AS_OF) == 2.0


def test_left_and_returned_years_since_last_entry_and_total_years_differ():
    profile = make_profile(
        entries=[
            Entry(entered_on=date(2023, 8, 15), status=Status.F1),
            Entry(entered_on=date(2026, 1, 10), status=Status.F1),
        ],
        exits=[Exit(exited_on=date(2025, 12, 15))],
    )
    first_stay = (date(2025, 12, 15) - date(2023, 8, 15)).days
    second_stay = (AS_OF - date(2026, 1, 10)).days
    assert years_in_us_since_last_entry(profile, AS_OF) == second_stay / 365
    assert total_years_in_us_across_all_stays(profile, AS_OF) == (first_stay + second_stay) / 365


def test_years_since_last_entry_is_zero_while_outside_the_us():
    profile = make_profile(
        entries=[Entry(entered_on=date(2023, 8, 15), status=Status.F1)],
        exits=[Exit(exited_on=date(2026, 6, 15))],
    )
    assert years_in_us_since_last_entry(profile, AS_OF) == 0.0


@pytest.mark.parametrize("missing", ["entries", "exits"])
def test_years_are_unknown_when_travel_is_not_recorded(missing):
    travel = {"entries": [Entry(entered_on=date(2024, 8, 15), status=Status.F1)], "exits": []}
    travel[missing] = None
    profile = make_profile(**travel)
    assert years_in_us_since_last_entry(profile, AS_OF) is Truth.UNKNOWN
    assert total_years_in_us_across_all_stays(profile, AS_OF) is Truth.UNKNOWN


def test_has_petition_with_form_and_result_also_checks_filing_date():
    profile = make_profile(petitions=[
        Petition(form="I-129", filed_on=date(2026, 4, 1), result=PetitionResult.DENIED),
        Petition(form="I-129", filed_on=date(2027, 1, 20), result=PetitionResult.PENDING),
    ])
    pending_or_approved = [PetitionResult.PENDING, PetitionResult.APPROVED]
    assert has_petition_with_form_and_result(profile, AS_OF, "I-129", pending_or_approved) is Truth.TRUE
    filed_later = date(2027, 1, 1)
    assert has_petition_with_form_and_result(profile, filed_later, "I-129", pending_or_approved) is Truth.FALSE
    assert has_petition_with_form_and_result(profile, AS_OF, "I-765", pending_or_approved) is Truth.FALSE


def test_has_petition_with_form_and_result_is_unknown_when_petitions_not_recorded():
    profile = make_profile(petitions=None)
    assert has_petition_with_form_and_result(profile, AS_OF, "I-129", [PetitionResult.PENDING]) is Truth.UNKNOWN
