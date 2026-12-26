"""Messages exchanged between Sprites, and the shapes the language model must return."""
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class JobState(StrEnum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    AWAITING_APPROVAL = "AWAITING_APPROVAL"
    APPROVED = "APPROVED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class TaskState(StrEnum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class ApprovalState(StrEnum):
    PENDING_APPROVAL = "PENDING_APPROVAL"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"


class ActionState(StrEnum):
    PENDING = "PENDING"
    EXECUTING = "EXECUTING"
    DONE = "DONE"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


Format = Literal[
    "x_post", "x_thread", "announcement", "marketing_brief", "summary", "daily_report",
    "content_calendar", "meme_concept", "short_script", "general",
]


class TaskRequest(BaseModel):
    task_id: str = Field(max_length=100)
    attempt: int = 1
    job_id: str
    kind: str
    objective: str
    payload: dict[str, Any] = {}


# ---- Coordinator plan -------------------------------------------------------

class ContentItem(BaseModel):
    format: Format = "general"
    count: int = Field(1, ge=1, le=5)
    notes: str = ""


class Plan(BaseModel):
    title: str = Field(max_length=120)
    objective: str
    needs_research: bool = True
    research_topic: str = ""
    finding_count: int = Field(5, ge=1, le=8)
    opportunity_count: int = Field(3, ge=0, le=5)
    recency: Literal["day", "week", "month", "any"] = "week"
    content: list[ContentItem] = Field(default_factory=list, max_length=4)

    @field_validator("finding_count", "opportunity_count", mode="before")
    @classmethod
    def clamp(cls, value, info):
        low, high = (1, 8) if info.field_name == "finding_count" else (0, 5)
        return max(low, min(high, int(value)))


# ---- Research ---------------------------------------------------------------

class Queries(BaseModel):
    queries: list[str] = Field(min_length=1, max_length=5)


class RawFinding(BaseModel):
    title: str
    summary: str
    source_ids: list[str]
    quote: str = ""
    event_date: str | None = None
    kind: Literal["fact", "opinion", "speculation"] = "fact"
    confidence: float = Field(0.5, ge=0, le=1)


class RawOpportunity(BaseModel):
    title: str
    why: str
    finding_numbers: list[int] = []


class RawResearch(BaseModel):
    executive_summary: str
    findings: list[RawFinding]
    opportunities: list[RawOpportunity] = []
    unresolved_questions: list[str] = []
    content_angles: list[str] = []


# ---- Editing and checking ---------------------------------------------------

class Draft(BaseModel):
    format: Format = "general"
    title: str = ""
    text: str
    finding_ids: list[str] = []
    rationale: str = ""

    @field_validator("text", mode="before")
    @classmethod
    def join_thread(cls, value):
        return "\n\n".join(map(str, value)) if isinstance(value, list) else value


class Drafts(BaseModel):
    drafts: list[Draft] = Field(min_length=1)


class DraftCheck(BaseModel):
    draft_number: int
    unsupported_claims: list[str] = []


class CheckResult(BaseModel):
    checks: list[DraftCheck]
