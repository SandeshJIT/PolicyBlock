"""Profile model: raw immigration facts about one person.

Profiles hold facts only (dates, statuses, filings). Conclusions such as
"years in US" are computed elsewhere, never stored here.
"""

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, model_validator

Status = Literal["F-1", "F-1 OPT", "F-1 STEM OPT", "H-1B", "J-1", "B-2"]
PetitionResult = Literal["pending", "approved", "denied"]


class _Fact(BaseModel):
    # Unknown keys are rejected, so derived values can't be slipped into a profile.
    model_config = ConfigDict(extra="forbid")


class StatusInterval(_Fact):
    status: Status
    start: date
    end: date | None = None  # None = still in this status

    @model_validator(mode="after")
    def end_not_before_start(self) -> "StatusInterval":
        if self.end is not None and self.end < self.start:
            raise ValueError(f"end {self.end} is before start {self.start}")
        return self


class Entry(_Fact):
    entered_on: date
    status: Status  # status admitted in


class Exit(_Fact):
    exited_on: date


class Petition(_Fact):
    form: str  # e.g. "I-765", "I-129"
    filed_on: date
    result: PetitionResult = "pending"


class Profile(_Fact):
    person_id: str
    name: str
    status_history: list[StatusInterval]
    entries: list[Entry] = []
    exits: list[Exit] = []
    petitions: list[Petition] = []
