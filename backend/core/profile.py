"""Profile model: raw immigration facts about one person.

Profiles hold facts only (dates, statuses, filings). Conclusions such as
"years in US" are computed elsewhere, never stored here.
"""

from datetime import date
from enum import StrEnum
from pathlib import Path

from pydantic import BaseModel, ConfigDict, TypeAdapter, model_validator

DEFAULT_PROFILES_PATH = Path(__file__).resolve().parent.parent / "data" / "profiles.json"


class Status(StrEnum):
    F1 = "F-1"
    F1_OPT = "F-1 OPT"
    F1_STEM_OPT = "F-1 STEM OPT"
    H1B = "H-1B"
    J1 = "J-1"
    B2 = "B-2"


class PetitionResult(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    DENIED = "denied"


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
    result: PetitionResult = PetitionResult.PENDING


class Profile(_Fact):
    person_id: str
    name: str
    status_history: list[StatusInterval]
    # None = not recorded (unknown); [] = recorded, and there are none.
    entries: list[Entry] | None = None
    exits: list[Exit] | None = None
    petitions: list[Petition] | None = None

    @model_validator(mode="after")
    def statuses_do_not_overlap(self) -> "Profile":
        # A status may end on the same day the next one starts (e.g. a change of status).
        ordered = sorted(self.status_history, key=lambda s: s.start)
        for prev, nxt in zip(ordered, ordered[1:]):
            if prev.end is None or nxt.start < prev.end:
                raise ValueError(
                    f"{prev.status} (from {prev.start}) overlaps {nxt.status} (from {nxt.start})"
                )
        return self


def load_profiles(path: Path = DEFAULT_PROFILES_PATH) -> list[Profile]:
    """Read and validate every profile in a JSON file (a list of profile objects)."""
    return TypeAdapter(list[Profile]).validate_json(path.read_text())
