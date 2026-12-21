"""Opt-in private user profile.

Low-income patients' health records are often fragmented across clinics,
pharmacies, and paper. Users may *choose* to keep a private profile so
each visit starts from what is already known — preferred language, home
clinic, insurance status, medication list, allergies, key conditions,
last preventive care — instead of re-explaining everything.

Privacy contract (see docs/private-profile.md):
- Opt-in only. No profile is created, read, or inferred without consent.
- Private by default: never public, never shared, never sold; the user
  can view, export, correct, and delete it at any time.
- Data minimization: only fields that make access advice faster/more
  accurate. No immigration status, no SSN, no payment details.
- Local-first in this prototype: the profile lives in a user-owned JSON
  file. A production deployment needs encryption at rest, access
  control, audit logging, and HIPAA review before holding real data.
"""
from __future__ import annotations

import json
import pathlib
from dataclasses import asdict, dataclass, field


@dataclass
class Profile:
    consent: bool = False
    preferred_language: str = ""          # "zh" | "en" | ...
    home_clinic: str = ""                 # source id, e.g. "sayre"
    insurance_status: str = ""            # "uninsured" | "medicaid" | ...
    medications: list[str] = field(default_factory=list)
    allergies: list[str] = field(default_factory=list)
    conditions: list[str] = field(default_factory=list)
    last_preventive_visit: str = ""       # ISO date, user-reported
    notes: str = ""

    def usable(self) -> bool:
        """A profile may personalize answers only with explicit consent."""
        return self.consent


class ProfileStore:
    """JSON file store owned by the user (prototype; see privacy contract)."""

    def __init__(self, path: str | pathlib.Path):
        self.path = pathlib.Path(path)

    def load(self) -> Profile | None:
        if not self.path.exists():
            return None
        data = json.loads(self.path.read_text(encoding="utf-8"))
        return Profile(**{k: v for k, v in data.items()
                          if k in Profile.__dataclass_fields__})

    def save(self, profile: Profile) -> None:
        if not profile.consent:
            raise ValueError("refusing to save a profile without consent")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            json.dumps(asdict(profile), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def export(self) -> str:
        profile = self.load()
        return json.dumps(asdict(profile) if profile else {},
                          ensure_ascii=False, indent=2)

    def delete(self) -> bool:
        if self.path.exists():
            self.path.unlink()
            return True
        return False


def profile_context(profile: Profile | None) -> dict:
    """Personalization hints for the answer service; empty without consent."""
    if profile is None or not profile.usable():
        return {}
    ctx: dict = {}
    if profile.preferred_language:
        ctx["language"] = profile.preferred_language
    if profile.home_clinic:
        ctx["home_clinic"] = profile.home_clinic
    if profile.insurance_status:
        ctx["insurance_status"] = profile.insurance_status
    if profile.medications:
        ctx["medication_count"] = len(profile.medications)
    return ctx
