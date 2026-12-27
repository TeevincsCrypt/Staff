"""User settings, stored in the Coordinator's database."""
from typing import Annotated, Literal
from zoneinfo import ZoneInfo, available_timezones

from pydantic import BaseModel, Field, StringConstraints, field_validator, model_validator

from .. import config
from ..db import Database

Line = Annotated[str, StringConstraints(max_length=1200)]


class Profile(BaseModel):
    id: str = Field(pattern=r"^[a-z0-9-]{1,40}$")
    name: str = Field(min_length=1, max_length=60)
    tone: str = Field("", max_length=300)
    style: str = Field("", max_length=600)
    sentence_length: str = Field("", max_length=100)
    vocabulary: str = Field("", max_length=300)
    avoid: list[Line] = Field(default_factory=list, max_length=60)
    platform_notes: str = Field("", max_length=300)
    examples: list[Line] = Field(default_factory=list, max_length=10)


class Briefing(BaseModel):
    enabled: bool = True
    time: str = Field("08:00", pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    timezone: str = "Africa/Lagos"
    request: str = Field(min_length=10, max_length=2000)

    @field_validator("timezone")
    @classmethod
    def known(cls, value):
        if value not in available_timezones():
            raise ValueError("Unknown time zone")
        ZoneInfo(value)
        return value


class Preferences(BaseModel):
    profiles: list[Profile] = Field(min_length=1, max_length=10)
    active_profile: str
    briefing: Briefing
    audio: Literal["off", "briefing", "all"] = "off"

    @field_validator("audio", mode="before")
    @classmethod
    def from_older_version(cls, value):
        return {True: "all", False: "off"}[value] if isinstance(value, bool) else value

    @model_validator(mode="after")
    def active_exists(self):
        if self.active_profile not in {p.id for p in self.profiles}:
            raise ValueError("The active profile does not exist")
        return self


DEFAULT_PROFILE = Profile(
    id="default", name="Clear and direct",
    tone="Informed, calm and a little dry. Confident without selling.",
    style="Open with the concrete news. Then say why it matters in one line. End when the point is made.",
    sentence_length="Short, with an occasional longer one",
    vocabulary="Everyday words. Technical terms only when the audience uses them.",
    avoid=["game-changer", "game changer", "revolutionize", "unlock", "dive in", "delve", "landscape", "in the world of",
           "buckle up", "LFG", "to the moon", "seamless", "leverage", "it's not just"],
    platform_notes="On X: no hashtags, no emoji strings, no links unless asked.",
    examples=[
        "Most wallets fail at the same moment: the first time something goes wrong and nobody can say what happened.",
        "Fees went down and usage didn't move. Cheap was never the thing people were waiting for.",
    ])


def load(db: Database) -> dict:
    saved = db.get_kv("preferences")
    if saved:
        return Preferences(**saved).model_dump()
    briefing = {k: v for k, v in config.settings()["briefing"].items() if k != "automation"}
    return Preferences(profiles=[DEFAULT_PROFILE], active_profile="default", briefing=Briefing(**briefing)).model_dump()


def save(db: Database, prefs: Preferences) -> dict:
    db.set_kv("preferences", prefs.model_dump())
    return prefs.model_dump()


def active_profile(prefs: dict) -> dict:
    return next(p for p in prefs["profiles"] if p["id"] == prefs["active_profile"])
