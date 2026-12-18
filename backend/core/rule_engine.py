"""Rule engine: checks one person against an approved rule.

Every condition is run (fact, then operator) and recorded in a trace, so the
verdict can always be explained. A person is affected when the rule applies
and no exception holds, using three-valued logic: a missing fact makes the
verdict "can't tell", and the finding lists which profile fields to ask for.
"""

from enum import StrEnum
from typing import Any

from pydantic import BaseModel

from core.facts import get_fact
from core.logic import Truth, all_of, any_of, not_
from core.operators import Operator, apply_operator
from core.profile import Profile
from core.rule import Block, Condition, Rule


class Verdict(StrEnum):
    AFFECTED = "affected"
    NOT_AFFECTED = "not_affected"
    CANT_TELL = "cant_tell"


class TraceLine(BaseModel):
    """The outcome of one condition for one person."""

    part: str  # "applies_if" or "exceptions"
    group: int  # which block of that part (blocks are ORed)
    fact: str
    args: dict[str, Any]
    actual: Any  # what the fact gave for this person
    op: Operator
    expected: Any  # the rule's value
    result: Truth
    quote: str
    ambiguous: bool
    assumption: str | None


class Finding(BaseModel):
    person_id: str
    name: str
    verdict: Verdict
    trace: list[TraceLine]
    missing_fields: list[str]  # only for CANT_TELL


class BatchResult(BaseModel):
    findings: list[Finding]
    counts: dict[Verdict, int]  # every verdict, including those with 0


_VERDICTS = {
    Truth.TRUE: Verdict.AFFECTED,
    Truth.FALSE: Verdict.NOT_AFFECTED,
    Truth.UNKNOWN: Verdict.CANT_TELL,
}


def evaluate(rule: Rule, profile: Profile) -> Finding:
    trace: list[TraceLine] = []
    applies = _check_blocks("applies_if", rule.applies_if, rule, profile, trace)
    exception_applies = _check_blocks("exceptions", rule.exceptions, rule, profile, trace)
    verdict = _VERDICTS[all_of([applies, not_(exception_applies)])]
    missing = _missing_fields(trace, profile) if verdict is Verdict.CANT_TELL else []
    return Finding(
        person_id=profile.person_id,
        name=profile.name,
        verdict=verdict,
        trace=trace,
        missing_fields=missing,
    )


def evaluate_all(rule: Rule, profiles: list[Profile]) -> BatchResult:
    findings = [evaluate(rule, profile) for profile in profiles]
    counts = {verdict: 0 for verdict in Verdict}
    for finding in findings:
        counts[finding.verdict] += 1
    return BatchResult(findings=findings, counts=counts)


def _check_blocks(
    part: str, blocks: list[Block], rule: Rule, profile: Profile, trace: list[TraceLine]
) -> Truth:
    """TRUE if any block holds; a block holds if all its conditions do. Adds each condition to the trace."""
    block_results = []
    for group, block in enumerate(blocks):
        lines = [
            _check_condition(part, group, condition, rule, profile)
            for condition in block.conditions
        ]
        trace.extend(lines)
        block_results.append(all_of(line.result for line in lines))
    return any_of(block_results)


def _check_condition(
    part: str, group: int, condition: Condition, rule: Rule, profile: Profile
) -> TraceLine:
    actual = get_fact(condition.fact).evaluate(profile, rule.effective_date, **condition.args)
    return TraceLine(
        part=part,
        group=group,
        fact=condition.fact,
        args=condition.args,
        actual=actual,
        op=condition.op,
        expected=condition.value,
        result=apply_operator(condition.op, actual, condition.value),
        quote=condition.quote,
        ambiguous=condition.ambiguous,
        assumption=condition.assumption,
    )


def _missing_fields(trace: list[TraceLine], profile: Profile) -> list[str]:
    """Profile fields that weren't recorded and left a condition UNKNOWN."""
    missing = set()
    for line in trace:
        if line.result is Truth.UNKNOWN:
            for field in get_fact(line.fact).requires:
                if getattr(profile, field) is None:
                    missing.add(field)
    return sorted(missing)
