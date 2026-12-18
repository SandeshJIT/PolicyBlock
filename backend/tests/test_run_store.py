import pytest

from core.profile import load_profiles
from core.rule import Rule
from core.rule_engine import evaluate_all
from core.run_store import RunNotFoundError, RunStore


@pytest.fixture
def rule(rule_data) -> Rule:
    return Rule.model_validate(rule_data)


def test_a_saved_run_can_be_read_back_by_its_id(rule):
    store = RunStore()
    result = evaluate_all(rule, load_profiles())
    run = store.save(rule, result)
    assert store.get(run.run_id) == run
    assert store.get(run.run_id).result.counts == result.counts


def test_each_run_gets_its_own_id(rule):
    store = RunStore()
    result = evaluate_all(rule, [])
    assert store.save(rule, result).run_id != store.save(rule, result).run_id


def test_unknown_run_id_raises():
    with pytest.raises(RunNotFoundError, match="no-such-run"):
        RunStore().get("no-such-run")
