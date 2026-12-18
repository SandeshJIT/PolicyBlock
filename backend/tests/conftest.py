import json
from pathlib import Path

import pytest

EXPECTED_RULE_PATH = (
    Path(__file__).resolve().parent.parent / "data" / "expected_rules" / "opt_verification_notice.json"
)


@pytest.fixture
def rule_data() -> dict:
    """The hand-written rule for the sample policy, as plain JSON data (a fresh copy per test)."""
    return json.loads(EXPECTED_RULE_PATH.read_text())
