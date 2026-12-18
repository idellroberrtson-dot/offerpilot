from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from ..services.llm import LLMClient


@dataclass
class AgentContext:
    """Plain-data view of the run handed to each agent (no ORM objects cross agents)."""

    run_id: int
    resume: dict[str, Any] | None
    job: dict[str, Any] | None
    shared: dict[str, Any] = field(default_factory=dict)
    session: AsyncSession | None = None
    llm: LLMClient | None = None


@dataclass
class AgentOutput:
    title: str
    summary: str
    detail: dict[str, Any]
    tokens: int = 0


class BaseAgent:
    key: str = ""
    name: str = ""
    role: str = ""
    description: str = ""
    icon: str = "spark"
    requires_resume: bool = True
    requires_job: bool = False

    async def run(self, ctx: AgentContext) -> AgentOutput:  # pragma: no cover - interface
        raise NotImplementedError