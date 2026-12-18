"""Fact registry.

A fact is a function that works out one value from a profile's raw data,
e.g. status_held_on(profile, as_of) gives the status the person held on that date.

The registry is a dictionary from each fact's name to its details. The AI writes
rules using fact names ("status_held_on"); the rules engine uses the registry to turn
a name back into code it can run.
"""

from collections.abc import Callable
from dataclasses import dataclass


class UnknownFactError(LookupError):
    """get_fact() was given a name that isn't registered."""


class FactRegistrationError(ValueError):
    """A fact couldn't be registered because its name is already taken."""


@dataclass
class Fact:
    """Everything the system knows about one fact."""

    name: str
    description: str
    requires: list[str]
    function: Callable

    def evaluate(self, *args, **kwargs):
        """Run the fact, e.g. fact.evaluate(profile, as_of)."""
        return self.function(*args, **kwargs)


class FactRegistry:
    def __init__(self):
        self.facts: dict[str, Fact] = {}  # name -> Fact

    def fact(self, name: str, description: str, requires: list[str]):
        """Decorator that adds a function to the registry:

        @registry.fact("status_held_on", "Status held on a date", requires=["status_history"])
        def status_held_on(profile, as_of): ...
        """

        def register(function: Callable) -> Callable:
            if name in self.facts:
                raise FactRegistrationError(f"fact '{name}' is already registered")
            self.facts[name] = Fact(name, description, requires, function)
            return function  # returned unchanged, so it can still be called directly

        return register

    def get_fact(self, name: str) -> Fact:
        if name not in self.facts:
            known = ", ".join(sorted(self.facts)) or "none"
            raise UnknownFactError(f"unknown fact '{name}'. Known facts: {known}")
        return self.facts[name]

    def list_facts(self) -> list[tuple[str, str]]:
        """(name, description) for every fact, sorted by name."""
        ordered = sorted(self.facts.values(), key=lambda f: f.name)
        return [(f.name, f.description) for f in ordered]


# One shared registry for the app, with short names for its methods.
registry = FactRegistry()
fact = registry.fact
get_fact = registry.get_fact
list_facts = registry.list_facts
