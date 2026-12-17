from datetime import date

import pytest
from pydantic import ValidationError

from core.profile import Profile, Status, StatusInterval

SAMPLE = {
    "person_id": "P001",
    "name": "Synthetic Person 1",
    "status_history": [
        {"status": "F-1", "start": "2024-08-20", "end": "2026-05-31"},
        {"status": "F-1 OPT", "start": "2026-06-01"},
    ],
    "entries": [{"entered_on": "2024-08-15", "status": "F-1"}],
    "exits": [{"exited_on": "2025-12-18"}],
    "petitions": [{"form": "I-765", "filed_on": "2026-03-01", "result": "approved"}],
}


def test_valid_sample_profile_loads():
    profile = Profile.model_validate(SAMPLE)
    assert profile.status_history[0].start == date(2024, 8, 20)
    assert profile.status_history[1].status is Status.F1_OPT
    assert profile.status_history[1].end is None


def test_interval_with_end_before_start_is_rejected():
    with pytest.raises(ValidationError, match="before start"):
        StatusInterval(status=Status.F1, start=date(2026, 6, 1), end=date(2026, 5, 31))


def test_unknown_status_is_rejected():
    with pytest.raises(ValidationError):
        StatusInterval(status="Z-9", start=date(2026, 6, 1))


def test_missing_list_is_unknown_not_empty():
    unknown = Profile.model_validate({**SAMPLE, "petitions": None})
    none_filed = Profile.model_validate({**SAMPLE, "petitions": []})
    assert unknown.petitions is None
    assert none_filed.petitions == []


def test_overlapping_status_intervals_are_rejected():
    overlapping = [
        {"status": "F-1", "start": "2024-08-20", "end": "2026-06-15"},
        {"status": "F-1 OPT", "start": "2026-06-01"},
    ]
    with pytest.raises(ValidationError, match="overlaps"):
        Profile.model_validate({**SAMPLE, "status_history": overlapping})


def test_status_may_end_on_the_day_the_next_starts():
    back_to_back = [
        {"status": "F-1 STEM OPT", "start": "2024-06-01", "end": "2026-10-01"},
        {"status": "H-1B", "start": "2026-10-01"},
    ]
    profile = Profile.model_validate({**SAMPLE, "status_history": back_to_back})
    assert profile.status_history[1].status is Status.H1B
