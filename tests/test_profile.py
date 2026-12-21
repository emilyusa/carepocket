import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from copilot.profile import Profile, ProfileStore, profile_context  # noqa: E402


def test_no_consent_no_save_no_context():
    with tempfile.TemporaryDirectory() as d:
        store = ProfileStore(pathlib.Path(d) / "profile.json")
        try:
            store.save(Profile(consent=False, preferred_language="zh"))
            raise AssertionError("should refuse")
        except ValueError:
            pass
    assert profile_context(Profile(consent=False, preferred_language="zh")) == {}
    assert profile_context(None) == {}


def test_consent_roundtrip_export_delete():
    with tempfile.TemporaryDirectory() as d:
        store = ProfileStore(pathlib.Path(d) / "profile.json")
        store.save(Profile(consent=True, preferred_language="zh",
                           home_clinic="sayre", insurance_status="uninsured",
                           medications=["metformin"]))
        loaded = store.load()
        assert loaded and loaded.home_clinic == "sayre"
        ctx = profile_context(loaded)
        assert ctx == {"language": "zh", "home_clinic": "sayre",
                       "insurance_status": "uninsured", "medication_count": 1}
        assert "sayre" in store.export()
        assert store.delete() is True
        assert store.load() is None
