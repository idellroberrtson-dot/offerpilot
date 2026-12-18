from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models import Job
from ..schemas import JobCreate, JobOut
from ..services.text import parse_job

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


def _enrich(description: str, title: str) -> dict:
    parsed = parse_job(description, title)
    parsed["category_coverage"] = []
    return parsed


@router.get("", response_model=list[JobOut])
async def list_jobs(db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(select(Job).order_by(Job.created_at.desc()))).scalars().all()
    return rows


@router.post("", response_model=JobOut, status_code=201)
async def create_job(body: JobCreate, db: AsyncSession = Depends(get_db)):
    job = Job(
        company=body.company.strip(),
        title=body.title.strip(),
        location=body.location,
        salary=body.salary,
        source_url=body.source_url,
        description=body.description,
        parsed=_enrich(body.description, body.title),
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)
    return job


@router.get("/{job_id}", response_model=JobOut)
async def get_job(job_id: int, db: AsyncSession = Depends(get_db)):
    job = await db.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="岗位不存在")
    return job


@router.delete("/{job_id}", status_code=204)
async def delete_job(job_id: int, db: AsyncSession = Depends(get_db)):
    job = await db.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="岗位不存在")
    await db.delete(job)
    await db.commit()