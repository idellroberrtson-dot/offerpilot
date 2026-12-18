from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from ..database import SessionLocal
from ..models import AgentRun, AgentStep, Job, Resume
from ..serializers import run_to_dict, step_to_dict
from ..services.llm import llm_client
from ..services.text import parse_job, parse_resume
from .base import AgentContext
from .broker import broker
from .specialists import AGENT_CLASSES

RUN_KINDS: dict[str, dict[str, Any]] = {
    "resume_audit": {
        "label": "简历诊断",
        "agents": ["resume_analyst"],
        "needs_resume": True,
        "needs_job": False,
        "description": "解析简历结构，输出 8 维 ATS 评分与逐条修改建议。",
    },
    "job_match": {
        "label": "岗位匹配",
        "agents": ["job_matcher"],
        "needs_resume": True,
        "needs_job": True,
        "description": "拆解 JD 必备 / 加分技能，与简历逐项比对并给出差距清单。",
    },
    "full_review": {
        "label": "全流程评审",
        "agents": ["resume_analyst", "job_matcher", "resume_tailor", "interview_coach", "action_planner"],
        "needs_resume": True,
        "needs_job": True,
        "description": "5 个智能体依次协作：诊断 → 匹配 → 定制简历 → 面试题 → 7 天行动计划。",
    },
}


class RunValidationError(ValueError):
    pass


async def _load_run(db, run_id: int) -> AgentRun | None:
    result = await db.execute(
        select(AgentRun).options(selectinload(AgentRun.steps)).where(AgentRun.id == run_id)
    )
    return result.scalar_one_or_none()


async def create_run(db, kind: str, resume_id: int | None, job_id: int | None, title: str | None = None) -> AgentRun:
    spec = RUN_KINDS.get(kind)
    if spec is None:
        raise RunValidationError(f"未知的评审类型：{kind}")
    resume = await db.get(Resume, resume_id) if resume_id else None
    job = await db.get(Job, job_id) if job_id else None
    if spec["needs_resume"] and resume is None:
        raise RunValidationError("该评审需要先选择一份简历")
    if spec["needs_job"] and job is None:
        raise RunValidationError("该评审需要先选择一个目标岗位")

    if title:
        run_title = title
    elif resume and job:
        run_title = f"{spec['label']} · {resume.title} × {job.company} {job.title}"
    elif resume:
        run_title = f"{spec['label']} · {resume.title}"
    else:
        run_title = spec["label"]

    run = AgentRun(
        kind=kind,
        title=run_title,
        status="queued",
        resume_id=resume_id,
        job_id=job_id,
        input={"resume_id": resume_id, "job_id": job_id, "kind": kind},
        output={"agents": {}},
        engine=llm_client.mode,
    )
    db.add(run)
    await db.flush()
    for pos, agent_key in enumerate(spec["agents"]):
        cls = AGENT_CLASSES[agent_key]
        db.add(
            AgentStep(
                run_id=run.id,
                position=pos,
                agent_key=agent_key,
                agent_name=cls.name,
                title=f"{cls.name} · 等待执行",
                status="pending",
                summary="",
                detail={},
            )
        )
    await db.commit()
    run = await _load_run(db, run.id)
    return run


async def _snapshot(run_id: int) -> dict[str, Any] | None:
    async with SessionLocal() as db:
        run = await _load_run(db, run_id)
        if run is None:
            return None
        return run_to_dict(run)


async def execute_run(run_id: int) -> None:
    """Run the agent pipeline in order, persisting every step so the UI can replay it."""
    started = time.perf_counter()
    current_step_id: int | None = None
    async with SessionLocal() as db:
        run = await _load_run(db, run_id)
        if run is None or run.status in ("completed", "failed"):
            return
        try:
            run.status = "running"
            await db.commit()
            await broker.publish(run_id, {"type": "run.updated", "run": run_to_dict(run)})

            resume_row = await db.get(Resume, run.resume_id) if run.resume_id else None
            job_row = await db.get(Job, run.job_id) if run.job_id else None
            resume = (
                {
                    "id": resume_row.id,
                    "title": resume_row.title,
                    "content": resume_row.content,
                    "parsed": resume_row.parsed or {},
                    "ats_score": resume_row.ats_score,
                }
                if resume_row
                else None
            )
            job = (
                {
                    "id": job_row.id,
                    "company": job_row.company,
                    "title": job_row.title,
                    "location": job_row.location,
                    "description": job_row.description,
                    "parsed": job_row.parsed or {},
                }
                if job_row
                else None
            )

            shared: dict[str, Any] = {}
            if resume:
                shared["resume_parsed"] = parse_resume(resume["content"])
                if isinstance(resume["parsed"].get("audit"), dict):
                    shared["audit"] = resume["parsed"]["audit"]
            if job:
                shared["job_parsed"] = parse_job(job["description"], job["title"])

            for step in sorted(run.steps, key=lambda s: s.position):
                current_step_id = step.id
                agent = AGENT_CLASSES[step.agent_key]()
                step.status = "running"
                step.title = f"{agent.name} · 正在分析"
                await db.commit()
                await broker.publish(run_id, {"type": "step.updated", "step": step_to_dict(step)})

                step_started = time.perf_counter()
                async with SessionLocal() as agent_db:
                    ctx = AgentContext(
                        run_id=run_id,
                        resume=resume,
                        job=job,
                        shared=shared,
                        session=agent_db,
                        llm=llm_client,
                    )
                    output = await agent.run(ctx)
                    await agent_db.commit()

                step.status = "completed"
                step.title = output.title
                step.summary = output.summary
                step.detail = output.detail
                step.tokens = output.tokens
                step.duration_ms = int((time.perf_counter() - step_started) * 1000)

                new_output = dict(run.output or {})
                agents_out = dict(new_output.get("agents") or {})
                agents_out[agent.key] = output.detail
                new_output["agents"] = agents_out
                new_output["engine"] = llm_client.mode
                run.output = new_output
                run.total_tokens = (run.total_tokens or 0) + output.tokens
                await db.commit()
                await broker.publish(run_id, {"type": "step.updated", "step": step_to_dict(step)})

            current_step_id = None
            new_output = dict(run.output or {})
            new_output["summary"] = _top_summary(run)
            run.output = new_output
            run.status = "completed"
            run.finished_at = datetime.now(timezone.utc)
            run.duration_ms = int((time.perf_counter() - started) * 1000)
            await db.commit()
            await broker.publish(run_id, {"type": "run.finished", "run": run_to_dict(run)})
        except Exception as exc:  # noqa: BLE001 - surface failure to UI instead of crashing
            await db.rollback()
            run = await _load_run(db, run_id)
            if run is None:
                return
            run.status = "failed"
            run.error = f"{type(exc).__name__}: {exc}"
            run.finished_at = datetime.now(timezone.utc)
            run.duration_ms = int((time.perf_counter() - started) * 1000)
            if current_step_id is not None:
                bad = next((s for s in run.steps if s.id == current_step_id), None)
                if bad is not None:
                    bad.status = "failed"
                    bad.summary = f"执行失败：{type(exc).__name__}"
            await db.commit()
            await broker.publish(run_id, {"type": "run.finished", "run": run_to_dict(run)})


def _top_summary(run: AgentRun) -> dict[str, Any]:
    agents = (run.output or {}).get("agents") or {}
    audit = (agents.get("resume_analyst") or {}).get("audit") or {}
    match = (agents.get("job_matcher") or {}).get("match") or {}
    plan = agents.get("action_planner") or {}
    return {
        "ats_score": audit.get("score"),
        "match_score": match.get("score"),
        "readiness_score": plan.get("readiness_score"),
        "verdict": plan.get("verdict") or match.get("verdict"),
    }