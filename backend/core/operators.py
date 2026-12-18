"""Operators: how a condition compares a fact's value with the rule's value.

Each operator is a small function, looked up by name in OPERATORS (the
strategy pattern). apply_operator adds the parts they share: an UNKNOWN fact
gives an UNKNOWN result, and values of different types raise an error instead
of quietly giving a wrong answer.

A fact's value of None means "has none" (e.g. no status that day): it matches
nothing with eq, ne and in, makes exists false, and can't be used with gte or lte.
"""

from enum import StrEnum
from typing import Any

from core.logic import Truth


class Operator(StrEnum):
    EQ = "eq"
    NE = "ne"
    GTE = "gte"
    LTE = "lte"
    IN = "in"
    EXISTS = "exists"


class OperatorTypeError(TypeError):
    """The fact's value and the rule's value can't be compared, e.g. a number with text."""


def _kind(value: Any) -> str:
    if value is None:
        return "nothing"
    if isinstance(value, bool):
        return "yes/no"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, str):
        return "text"
    return type(value).__name__


def _check_same_kind(actual: Any, expected: Any, none_allowed: bool = True) -> None:
    if actual is None and none_allowed:
        return
    if _kind(actual) != _kind(expected):
        raise OperatorTypeError(
            f"can't compare {actual!r} ({_kind(actual)}) with {expected!r} ({_kind(expected)})"
        )


def _eq(actual: Any, expected: Any) -> bool:
    _check_same_kind(actual, expected)
    return actual == expected


def _ne(actual: Any, expected: Any) -> bool:
    _check_same_kind(actual, expected)
    return actual != expected


def _gte(actual: Any, expected: Any) -> bool:
    _check_same_kind(actual, expected, none_allowed=False)
    return actual >= expected


def _lte(actual: Any, expected: Any) -> bool:
    _check_same_kind(actual, expected, none_allowed=False)
    return actual <= expected


def _in(actual: Any, expected: Any) -> bool:
    if not isinstance(expected, list):
        raise OperatorTypeError(f"'in' needs a list, got {expected!r}")
    for item in expected:
        _check_same_kind(actual, item)
    return actual in expected


def _exists(actual: Any, expected: Any) -> bool:
    return actual is not None


OPERATORS = {
    Operator.EQ: _eq,
    Operator.NE: _ne,
    Operator.GTE: _gte,
    Operator.LTE: _lte,
    Operator.IN: _in,
    Operator.EXISTS: _exists,
}


def apply_operator(op: Operator, actual: Any, expected: Any) -> Truth:
    """Compare a fact's value (actual) with the rule's value (expected)."""
    if actual is Truth.UNKNOWN:
        return Truth.UNKNOWN
    return Truth.TRUE if OPERATORS[op](actual, expected) else Truth.FALSE
