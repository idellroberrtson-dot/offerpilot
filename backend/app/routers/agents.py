from __future__ import annotations

import asyncio
import json
from typing import AsyncIterator

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ..agents.broker import broker
from ..agents.orchestrator import RUN_KINDS, RunValidationError, create_run, execute_run
from ..agents.specialists import AGENT_CATALOG
from ..database import SessionLocal, get_db
from ..models import AgentRun
from ..schemas import RunCreate, RunOut
from ..serializers import run_to_dict

router = APIRouter(prefix="/api/agents", tags=["agents"])


def _sse(event: dict) -> str:
    return f"event: {event.get('type', 'message')}\ndata: {json.dumps(event, ensure_ascii=False, default=str)}\n\n"


@router.get("/catalog")
async def catalog():
    return {
        "agents": AGENT_CATALOG,
        "kinds": [
            {"key": k, "label": v["label"], "description": v["description"], "agents": v["agents"], "needs_job": v["needs_job"]}
            for k, v in RUN_KINDS.items()
        ],
    }


@router.post("/runs", response_model=RunOut, status_code=202)
async def start_run(body: RunCreate, background: BackgroundTasks, db: AsyncSession = Depends(get_db)):
    try:
        run = await create_run(db, body.kind, body.resume_id, body.job_id)
    except RunValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    background.add_task(execute_run, run.id)
    return run_to_dict(run)


@router.get("/runs", response_model=list[RunOut])
async def list_runs(limit: int = 30, db: AsyncSession = Depends(get_db)):
    rows = (
        await db.execute(
            select(AgentRun).options(selectinload(AgentRun.steps)).order_by(AgentRun.created_at.desc(), AgentRun.id.desc()).limit(min(limit, 100))
        )
    ).scalars().all()
    return [run_to_dict(r, with_steps=False) for r in rows]


@router.get("/runs/{run_id}", response_model=RunOut)
async def get_run(run_id: int, db: AsyncSession = Depends(get_db)):
    run = (
        await db.execute(select(AgentRun).options(selectinload(AgentRun.steps)).where(AgentRun.id == run_id))
    ).scalar_one_or_none()
    if run is None:
        raise HTTPException(status_code=404, detail="评审记录不存在")
    return run_to_dict(run)


@router.get("/runs/{run_id}/events")
async def stream_run(run_id: int):
    """Server-Sent Events: snapshot first, then live step updates until the run finishes."""
    queue = broker.subscribe(run_id)

    async def generator() -> AsyncIterator[str]:
        try:
            async with SessionLocal() as db:
                run = (
                    await db.execute(select(AgentRun).options(selectinload(AgentRun.steps)).where(AgentRun.id == run_id))
                ).scalar_one_or_none()
                snapshot = run_to_dict(run) if run else None
            if snapshot is None:
                yield _sse({"type": "error", "message": "run not found"})
                return
            yield _sse({"type": "snapshot", "run": snapshot})
            if snapshot["status"] in ("completed", "failed"):
                return
            while True:
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=15)
                except asyncio.TimeoutError:
                    yield ": ping\n\n"
                    continue
                yield _sse(event)
                if event.get("type") == "run.finished":
                    break
        finally:
            broker.unsubscribe(run_id, queue)

    return StreamingResponse(
        generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive", "X-Accel-Buffering": "no"},
    )