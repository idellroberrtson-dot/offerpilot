from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from ..database import get_db
from ..models import AgentRun, Application, InterviewQuestion, Job, Resume
from ..serializers import run_to_dict
from ..services.text import CATEGORY_ORDER

router = APIRouter(prefix="/api", tags=["dashboard"])

STAGES = [
    {"key": "wishlist", "label": "想投递"},
    {"key": "applied", "label": "已投递"},
    {"key": "assessment", "label": "笔试 / 测评"},
    {"key": "interview", "label": "面试中"},
    {"key": "offer", "label": "已获 Offer"},
    {"key": "rejected", "label": "已结束"},
]


def _as_aware(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


@router.get("/dashboard")
async def dashboard(db: AsyncSession = Depends(get_db)):
    resumes = (await db.execute(select(Resume).order_by(Resume.updated_at.desc()))).scalars().all()
    jobs = (await db.execute(select(Job).order_by(Job.created_at.desc()))).scalars().all()
    apps = (await db.execute(select(Application).options(joinedload(Application.job)))).scalars().unique().all()
    questions = (await db.execute(select(InterviewQuestion))).scalars().all()
    runs = (
        await db.execute(
            select(AgentRun).options(selectinload(AgentRun.steps)).order_by(AgentRun.created_at.desc(), AgentRun.id.desc()).limit(6)
        )
    ).scalars().all()

    stage_counts = {s["key"]: 0 for s in STAGES}
    for a in apps:
        stage_counts[a.stage] = stage_counts.get(a.stage, 0) + 1

    scored = [r.ats_score for r in resumes if r.ats_score is not None]
    avg_ats = round(sum(scored) / len(scored)) if scored else None

    now = datetime.now(timezone.utc)
    upcoming = []
    for a in apps:
        due = _as_aware(a.next_action_at)
        if a.next_action and due is not None and a.stage not in ("offer", "rejected"):
            upcoming.append(
                {
                    "id": a.id,
                    "job_id": a.job_id,
                    "company": a.job.company if a.job else "",
                    "title": a.job.title if a.job else "",
                    "stage": a.stage,
                    "next_action": a.next_action,
                    "next_action_at": due.isoformat(),
                    "days_left": (due.date() - now.date()).days,
                }
            )
    upcoming.sort(key=lambda x: x["next_action_at"])

    # aggregate skill categories across all resumes (coverage radar on dashboard)
    cat_counts = {c: 0 for c in CATEGORY_ORDER}
    skill_set: set[str] = set()
    for r in resumes:
        for s in (r.parsed or {}).get("skills", []):
            cat = s.get("category")
            if cat in cat_counts:
                cat_counts[cat] += 1
            skill_set.add(s.get("name", ""))
    category_coverage = [{"category": c, "count": cat_counts[c]} for c in CATEGORY_ORDER]

    latest_matches = []
    for j in jobs:
        lm = (j.parsed or {}).get("last_match")
        if lm:
            latest_matches.append(
                {"job_id": j.id, "company": j.company, "title": j.title, **{k: lm.get(k) for k in ("score", "verdict", "tone", "resume_id", "resume_title")}}
            )
    latest_matches.sort(key=lambda x: -(x.get("score") or 0))

    return {
        "stats": {
            "resume_count": len(resumes),
            "job_count": len(jobs),
            "application_count": len(apps),
            "active_application_count": sum(v for k, v in stage_counts.items() if k not in ("offer", "rejected")),
            "interviewing_count": stage_counts.get("interview", 0),
            "offer_count": stage_counts.get("offer", 0),
            "avg_ats": avg_ats,
            "question_count": len(questions),
            "mastered_count": sum(1 for q in questions if q.mastered),
            "llm_tokens": sum((r.total_tokens or 0) for r in runs),
        },
        "stages": [{"key": s["key"], "label": s["label"], "count": stage_counts.get(s["key"], 0)} for s in STAGES],
        "funnel": [
            {"key": s["key"], "label": s["label"], "count": stage_counts.get(s["key"], 0)}
            for s in STAGES
            if s["key"] != "rejected"
        ],
        "recent_runs": [run_to_dict(r, with_steps=False) for r in runs],
        "upcoming": upcoming[:5],
        "category_coverage": category_coverage,
        "latest_matches": latest_matches[:5],
        "skill_count": len(skill_set),
    }