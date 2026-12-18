from __future__ import annotations

from typing import Any

from .models import AgentRun, AgentStep, Application, Job, Resume


def step_to_dict(step: AgentStep) -> dict[str, Any]:
    return {
        "id": step.id,
        "run_id": step.run_id,
        "position": step.position,
        "agent_key": step.agent_key,
        "agent_name": step.agent_name,
        "title": step.title,
        "status": step.status,
        "summary": step.summary or "",
        "detail": step.detail or {},
        "tokens": step.tokens or 0,
        "duration_ms": step.duration_ms or 0,
    }


def run_to_dict(run: AgentRun, *, with_steps: bool = True) -> dict[str, Any]:
    data: dict[str, Any] = {
        "id": run.id,
        "kind": run.kind,
        "title": run.title,
        "status": run.status,
        "resume_id": run.resume_id,
        "job_id": run.job_id,
        "engine": run.engine,
        "total_tokens": run.total_tokens or 0,
        "duration_ms": run.duration_ms or 0,
        "error": run.error,
        "output": run.output or {},
        "created_at": run.created_at,
        "finished_at": run.finished_at,
    }
    if with_steps:
        data["steps"] = [step_to_dict(s) for s in sorted(run.steps, key=lambda s: s.position)]
    return data


def resume_to_dict(r: Resume) -> dict[str, Any]:
    return {
        "id": r.id,
        "title": r.title,
        "file_name": r.file_name,
        "content": r.content,
        "parsed": r.parsed or {},
        "ats_score": r.ats_score,
        "created_at": r.created_at,
        "updated_at": r.updated_at,
    }


def job_to_dict(j: Job) -> dict[str, Any]:
    return {
        "id": j.id,
        "company": j.company,
        "title": j.title,
        "location": j.location,
        "salary": j.salary,
        "source_url": j.source_url,
        "description": j.description,
        "parsed": j.parsed or {},
        "created_at": j.created_at,
    }


def application_to_dict(a: Application) -> dict[str, Any]:
    job = a.job
    return {
        "id": a.id,
        "job_id": a.job_id,
        "resume_id": a.resume_id,
        "stage": a.stage,
        "priority": a.priority,
        "next_action": a.next_action,
        "next_action_at": a.next_action_at,
        "notes": a.notes,
        "created_at": a.created_at,
        "updated_at": a.updated_at,
        "job": {
            "id": job.id,
            "company": job.company,
            "title": job.title,
            "location": job.location,
            "salary": job.salary,
            "match": (job.parsed or {}).get("last_match"),
        }
        if job
        else None,
    }