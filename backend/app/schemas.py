from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ResumeCreate(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    content: str = Field(min_length=20)


class ResumeUpdate(BaseModel):
    title: str | None = Field(default=None, max_length=120)
    content: str | None = Field(default=None, min_length=20)


class JobCreate(BaseModel):
    company: str = Field(min_length=1, max_length=120)
    title: str = Field(min_length=1, max_length=120)
    description: str = Field(min_length=20)
    location: str | None = None
    salary: str | None = None
    source_url: str | None = None


class ApplicationCreate(BaseModel):
    job_id: int
    resume_id: int | None = None
    stage: str = "wishlist"
    priority: str = "medium"
    next_action: str | None = None
    next_action_at: datetime | None = None
    notes: str | None = None


class ApplicationUpdate(BaseModel):
    stage: str | None = None
    priority: str | None = None
    next_action: str | None = None
    next_action_at: datetime | None = None
    notes: str | None = None


class RunCreate(BaseModel):
    kind: str
    resume_id: int | None = None
    job_id: int | None = None


class QuestionUpdate(BaseModel):
    mastered: bool


class ResumeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    file_name: str | None
    content: str
    parsed: dict
    ats_score: int | None
    created_at: datetime
    updated_at: datetime


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    company: str
    title: str
    location: str | None
    salary: str | None
    source_url: str | None
    description: str
    parsed: dict
    created_at: datetime


class ApplicationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    job_id: int
    resume_id: int | None
    stage: str
    priority: str
    next_action: str | None
    next_action_at: datetime | None
    notes: str | None
    created_at: datetime
    updated_at: datetime
    job: dict | None = None


class QuestionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    job_id: int
    resume_id: int | None
    run_id: int | None
    category: str
    question: str
    hint: str
    evidence: str | None
    difficulty: str
    mastered: bool
    created_at: datetime


class StepOut(BaseModel):
    id: int
    run_id: int
    position: int
    agent_key: str
    agent_name: str
    title: str
    status: str
    summary: str
    detail: dict
    tokens: int
    duration_ms: int


class RunOut(BaseModel):
    id: int
    kind: str
    title: str
    status: str
    resume_id: int | None
    job_id: int | None
    engine: str
    total_tokens: int
    duration_ms: int
    error: str | None
    output: dict
    created_at: datetime
    finished_at: datetime | None
    steps: list[StepOut] = []