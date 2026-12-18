"""Extraction: turn a policy's text into a draft Rule using the model.

The prompt gives the model the policy, the facts it may use, and the JSON shape
to reply in. The reply is checked by the Rule model. If it is invalid, the model
gets one more try with the error message; after that, a readable error is raised.
Only validated results are cached, so a bad reply is never reused.
"""

import hashlib
from collections.abc import Callable
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ValidationError, model_validator

from ai import llm
from core.facts import list_facts
from core.operators import Operator
from core.profile import Status
from core.rule import Rule

CACHE_DIR = Path(__file__).resolve().parent.parent / "data" / "cache"
MAX_POLICY_CHARS = 20_000
MAX_ATTEMPTS = 2
MAX_ERROR_CHARS = 2_000

REPLY_SHAPE = """{
  "is_policy": true,
  "reason": "one sentence on what the document is",
  "rule": {
    "effective_date": "YYYY-MM-DD",
    "effective_date_quote": "...",
    "deadline": "YYYY-MM-DD",
    "deadline_quote": "...",
    "action": "what affected people must do, in plain words",
    "action_quote": "...",
    "applies_if": [{"conditions": [CONDITION, ...]}],
    "exceptions": [{"conditions": [CONDITION, ...]}]
  },
  "unmapped": [{"quote": "...", "reason": "..."}]
}
where each CONDITION is:
{"fact": "...", "args": {}, "op": "...", "value": ..., "quote": "...",
 "ambiguous": false, "candidate_facts": [], "assumption": null}"""

PROMPT = """You turn an immigration policy into a structured rule that code will check against people's records.

Reply with JSON only, in exactly this shape:
{shape}

Instructions:
1. If the document is not an immigration policy (for example a recipe, a news article or a letter), reply with is_policy false, a one-sentence reason, and rule null.
2. applies_if says who the policy covers; exceptions says who is let off even if covered. Each is a list of blocks: a person matches a block when ALL of its conditions hold, and matches the list when ANY block does.
3. Use ONLY these facts (name: description). Every fact is checked as of the rule's effective_date.
{facts}
4. op is one of: {operators}. Use "in" with a list value, and "gte" or "lte" with a number. "exists" only checks that the fact has a value (for example, holds any status). For a fact that returns true or false, use "eq" with true or false.
5. Write statuses exactly as: {statuses}.
6. Copy every quote word for word from the policy. Never paraphrase or invent text.
7. If wording could match more than one fact, set ambiguous to true, list every possible fact in candidate_facts, pick the most likely one as fact, and explain the pick in assumption.
8. If a requirement can't be expressed with these facts, don't guess: leave it out of the rule and add it to unmapped with its quote and the reason.
9. Write dates as YYYY-MM-DD, and use only dates that appear in the policy.

Policy:
<<<
{policy}
>>>"""

RETRY_NOTE = "\n\nYour previous reply was invalid:\n{error}\nReply again with corrected JSON only."


class ExtractionError(Exception):
    """The policy couldn't be turned into a valid rule."""


class NotAPolicyError(ExtractionError):
    """The document isn't a policy."""


class PolicyTooLongError(ExtractionError):
    """The policy is over MAX_POLICY_CHARS, so it isn't sent to the model."""


class Unmapped(BaseModel):
    """A requirement the model found but couldn't express with the known facts."""

    quote: str
    reason: str


class _ModelReply(BaseModel):
    is_policy: bool
    reason: str
    rule: Rule | None = None
    unmapped: list[Unmapped] = []

    @model_validator(mode="after")
    def policy_has_a_rule(self) -> "_ModelReply":
        if self.is_policy and self.rule is None:
            raise ValueError("is_policy is true but rule is missing")
        return self

    @model_validator(mode="after")
    def only_the_admin_approves(self) -> "_ModelReply":
        if self.rule:
            for condition in self.rule.all_conditions():
                condition.manually_approved = False
        return self


class ExtractionResult(BaseModel):
    rule: Rule
    unmapped: list[Unmapped]
    source: Literal["live", "cached"]


def build_prompt(policy_text: str) -> str:
    facts = "\n".join(f"   - {name}: {description}" for name, description in list_facts())
    return PROMPT.format(
        shape=REPLY_SHAPE,
        facts=facts,
        operators=", ".join(f'"{op.value}"' for op in Operator),
        statuses=", ".join(f'"{status.value}"' for status in Status),
        policy=policy_text,
    )


def extract_rule(
    policy_text: str,
    complete: Callable[[str], str] = llm.complete,
    cache_dir: Path = CACHE_DIR,
) -> ExtractionResult:
    if len(policy_text) > MAX_POLICY_CHARS:
        raise PolicyTooLongError(
            f"The policy is too long ({len(policy_text)} characters; the limit is {MAX_POLICY_CHARS})."
        )
    prompt = build_prompt(policy_text)
    cache_file = cache_dir / f"{_cache_key(prompt)}.json"
    if cache_file.exists():
        reply = _ModelReply.model_validate_json(cache_file.read_text())
        return ExtractionResult(rule=reply.rule, unmapped=reply.unmapped, source="cached")

    reply = _ask_with_retry(prompt, complete)
    if not reply.is_policy:
        raise NotAPolicyError(f"This doesn't look like a policy: {reply.reason}")
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_file.write_text(reply.model_dump_json(indent=2))
    return ExtractionResult(rule=reply.rule, unmapped=reply.unmapped, source="live")


def _ask_with_retry(prompt: str, complete: Callable[[str], str]) -> _ModelReply:
    """Ask the model; if the reply is invalid, ask once more with the error added."""
    error = None
    for _ in range(MAX_ATTEMPTS):
        text = prompt if error is None else prompt + RETRY_NOTE.format(error=error)
        try:
            return _ModelReply.model_validate_json(complete(text))
        except ValidationError as invalid:  # bad JSON, or JSON that breaks the Rule model
            error = str(invalid)[:MAX_ERROR_CHARS]
    raise ExtractionError(f"The model returned invalid output twice. Last error: {error}")


def _cache_key(prompt: str) -> str:
    return hashlib.sha256(f"{llm.MODEL}\n{prompt}".encode()).hexdigest()
