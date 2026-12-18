import pytest

from core.facts import FactRegistrationError, FactRegistry, UnknownFactError
from core.logic import Truth
from core.profile import Profile

PROFILE = Profile(person_id="P", name="Synthetic", status_history=[], entries=[])


def test_registered_fact_is_found_by_name():
    registry = FactRegistry()

    @registry.fact("has_entries", "Whether any entry is recorded", requires=["entries"])
    def has_entries(profile: Profile) -> Truth:
        return Truth.TRUE if profile.entries else Truth.FALSE

    fact = registry.get_fact("has_entries")

    assert fact.name == "has_entries"
    assert fact.description == "Whether any entry is recorded"
    assert fact.requires == ["entries"]
    assert fact.evaluate(PROFILE) is Truth.FALSE
    assert has_entries(PROFILE) is Truth.FALSE


def test_unknown_fact_raises_clear_error():
    registry = FactRegistry()

    @registry.fact("known", "A known fact", requires=[])
    def known(profile: Profile) -> Truth:
        return Truth.TRUE

    with pytest.raises(UnknownFactError, match="'missing'.*Known facts: known"):
        registry.get_fact("missing")


def test_list_facts_is_sorted_by_name():
    registry = FactRegistry()

    @registry.fact("zeta", "Last by name", requires=[])
    def zeta(profile: Profile) -> Truth:
        return Truth.TRUE

    @registry.fact("alpha", "First by name", requires=[])
    def alpha(profile: Profile) -> Truth:
        return Truth.TRUE

    assert registry.list_facts() == [
        ("alpha", "First by name"),
        ("zeta", "Last by name"),
    ]


def test_duplicate_name_is_rejected():
    registry = FactRegistry()

    @registry.fact("dup", "First", requires=[])
    def first(profile: Profile) -> Truth:
        return Truth.TRUE

    with pytest.raises(FactRegistrationError, match="already registered"):

        @registry.fact("dup", "Second", requires=[])
        def second(profile: Profile) -> Truth:
            return Truth.TRUE
