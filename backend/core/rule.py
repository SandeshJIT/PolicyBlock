"""Rule model: what the AI drafts from a policy and the admin approves.

A rule says who a policy applies to (applies_if), who is let off anyway (exceptions),
what they must do, and by when. Every condition and date carries the verbatim
quote it came from, so it can be checked against the policy text.

Conditions are checked against a person's facts as of the rule's effective date.
"""

from datetime import date
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator

import core.profile_facts  # noqa: F401  (importing it registers the facts, so names can be checked)
from core.facts import UnknownFactError, get_fact
from core.operators import Operator

# Text that must say something: blank or whitespace-only is rejected.
NonBlank = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class _Strict(BaseModel):
    # Unknown keys are rejected, so a typo in the AI's output isn't silently ignored.
    model_config = ConfigDict(extra="forbid")


def _check_fact_is_registered(name: str) -> None:
    try:
        get_fact(name)
    except UnknownFactError as error:
        # pydantic only turns ValueError into a validation error.
        raise ValueError(str(error)) from None


class Condition(_Strict):
    """One check on a person, e.g. status_held_on in ["F-1 OPT", "F-1 STEM OPT"]."""

    fact: str
    args: dict[str, Any] = {}
    op: Operator
    value: Any = None
    quote: NonBlank
    ambiguous: bool = False
    candidate_facts: list[str] = []
    assumption: NonBlank | None = None
    manually_approved: bool = False

    @field_validator("fact")
    @classmethod
    def fact_is_registered(cls, name: str) -> str:
        _check_fact_is_registered(name)
        return name

    @field_validator("candidate_facts")
    @classmethod
    def candidate_facts_are_registered(cls, names: list[str]) -> list[str]:
        for name in names:
            _check_fact_is_registered(name)
        return names

    @model_validator(mode="after")
    def ambiguous_condition_is_complete(self) -> "Condition":
        if not self.ambiguous:
            return self
        if len(self.candidate_facts) < 2:
            raise ValueError("an ambiguous condition needs at least two candidate_facts")
        if self.fact not in self.candidate_facts:
            raise ValueError(f"fact '{self.fact}' must be one of its candidate_facts")
        if self.assumption is None:
            raise ValueError("an ambiguous condition needs an assumption explaining the pick")
        return self


class Block(_Strict):
    """Conditions that must all hold (AND)."""

    conditions: list[Condition] = Field(min_length=1)


class Rule(_Strict):
    applies_if: list[Block] = Field(min_length=1)  # in scope if any block holds (OR)
    exceptions: list[Block] = []  # let off if any block holds (OR)

    effective_date: date
    effective_date_quote: NonBlank
    deadline: date
    deadline_quote: NonBlank
    action: NonBlank
    action_quote: NonBlank

    def all_conditions(self) -> list[Condition]:
        blocks = self.applies_if + self.exceptions
        return [condition for block in blocks for condition in block.conditions]

    def unapproved_conditions(self) -> list[Condition]:
        return [condition for condition in self.all_conditions() if not condition.manually_approved]
