import pytest

from core.logic import Truth, all_of, any_of, not_

TRUE, FALSE, UNKNOWN = Truth.TRUE, Truth.FALSE, Truth.UNKNOWN


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        (TRUE, TRUE, TRUE),
        (TRUE, FALSE, FALSE),
        (TRUE, UNKNOWN, UNKNOWN),
        (FALSE, TRUE, FALSE),
        (FALSE, FALSE, FALSE),
        (FALSE, UNKNOWN, FALSE),
        (UNKNOWN, TRUE, UNKNOWN),
        (UNKNOWN, FALSE, FALSE),
        (UNKNOWN, UNKNOWN, UNKNOWN),
    ],
)
def test_all_of_truth_table(a, b, expected):
    assert all_of([a, b]) is expected


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        (TRUE, TRUE, TRUE),
        (TRUE, FALSE, TRUE),
        (TRUE, UNKNOWN, TRUE),
        (FALSE, TRUE, TRUE),
        (FALSE, FALSE, FALSE),
        (FALSE, UNKNOWN, UNKNOWN),
        (UNKNOWN, TRUE, TRUE),
        (UNKNOWN, FALSE, UNKNOWN),
        (UNKNOWN, UNKNOWN, UNKNOWN),
    ],
)
def test_any_of_truth_table(a, b, expected):
    assert any_of([a, b]) is expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [(TRUE, FALSE), (FALSE, TRUE), (UNKNOWN, UNKNOWN)],
)
def test_not_truth_table(value, expected):
    assert not_(value) is expected


def test_all_of_false_beats_unknown():
    assert all_of([FALSE, UNKNOWN]) == FALSE


def test_any_of_true_beats_unknown():
    assert any_of([TRUE, UNKNOWN]) == TRUE
