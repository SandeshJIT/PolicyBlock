from core.profile import load_profiles


def test_load_profiles_reads_the_synthetic_data():
    assert load_profiles()
