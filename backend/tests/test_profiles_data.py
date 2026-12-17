import json
from pathlib import Path

from core.profile import Profile

PROFILES_FILE = Path(__file__).resolve().parent.parent / "data" / "profiles.json"


def test_all_synthetic_profiles_load():
    raw = json.loads(PROFILES_FILE.read_text())
    profiles = [Profile.model_validate(p) for p in raw]

    assert 16 <= len(profiles) <= 20
    assert len({p.person_id for p in profiles}) == len(profiles)
