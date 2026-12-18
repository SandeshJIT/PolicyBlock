"""Three-valued (Kleene) logic: TRUE, FALSE, or UNKNOWN when a fact is missing."""

from collections.abc import Iterable
from enum import Enum


class Truth(Enum):
    TRUE = "true"
    FALSE = "false"
    UNKNOWN = "unknown"


def all_of(values: Iterable[Truth]) -> Truth:
    """Any FALSE -> FALSE; else any UNKNOWN -> UNKNOWN; else TRUE."""
    values = list(values)
    if Truth.FALSE in values:
        return Truth.FALSE
    if Truth.UNKNOWN in values:
        return Truth.UNKNOWN
    return Truth.TRUE


def any_of(values: Iterable[Truth]) -> Truth:
    """Any TRUE -> TRUE; else any UNKNOWN -> UNKNOWN; else FALSE."""
    values = list(values)
    if Truth.TRUE in values:
        return Truth.TRUE
    if Truth.UNKNOWN in values:
        return Truth.UNKNOWN
    return Truth.FALSE


_NOT = {Truth.TRUE: Truth.FALSE, Truth.FALSE: Truth.TRUE, Truth.UNKNOWN: Truth.UNKNOWN}


def not_(value: Truth) -> Truth:
    """Swap TRUE and FALSE; UNKNOWN stays UNKNOWN."""
    return _NOT[value]
