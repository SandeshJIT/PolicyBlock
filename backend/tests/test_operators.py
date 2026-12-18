import pytest

from core.logic import Truth
from core.operators import Operator, OperatorTypeError, apply_operator
from core.profile import Status

OPT_STATUSES = ["F-1 OPT", "F-1 STEM OPT"]


@pytest.mark.parametrize("op, actual, expected, result", [
    ("eq", True, True, Truth.TRUE),
    ("eq", False, True, Truth.FALSE),
    ("ne", Status.F1, "H-1B", Truth.TRUE),
    ("ne", Status.F1, "F-1", Truth.FALSE),
    ("gte", 2.0, 2, Truth.TRUE),
    ("gte", 1.5, 2, Truth.FALSE),
    ("lte", 1.5, 2, Truth.TRUE),
    ("lte", 2.5, 2, Truth.FALSE),
    ("in", Status.F1_OPT, OPT_STATUSES, Truth.TRUE),
    ("in", Status.H1B, OPT_STATUSES, Truth.FALSE),
    ("in", None, OPT_STATUSES, Truth.FALSE),  # no status matches nothing
    ("exists", Status.F1, None, Truth.TRUE),
    ("exists", None, None, Truth.FALSE),
])
def test_operator_gives_true_or_false(op, actual, expected, result):
    assert apply_operator(Operator(op), actual, expected) is result


@pytest.mark.parametrize("op", list(Operator))
def test_unknown_input_gives_unknown(op):
    assert apply_operator(op, Truth.UNKNOWN, 2) is Truth.UNKNOWN


@pytest.mark.parametrize("op, actual, expected", [
    ("eq", 2, "2"),  # number vs text
    ("eq", True, 1),  # yes/no vs number
    ("gte", 2.5, "2"),
    ("gte", None, 2),  # nothing can't be ordered
    ("in", Status.F1, [2]),
    ("in", Status.F1, "F-1"),  # in needs a list
])
def test_type_mismatch_raises(op, actual, expected):
    with pytest.raises(OperatorTypeError):
        apply_operator(Operator(op), actual, expected)
