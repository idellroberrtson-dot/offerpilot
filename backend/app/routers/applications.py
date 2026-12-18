from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models import Application, Job
from ..schemas import ApplicationCreate, ApplicationOut, ApplicationUpdate
from ..serializers import application_to_dict

router = APIRouter(prefix="/api/applications", tags=["applications"])

STAGES = ["wishlist", "applied", "assessment", "interview", "offer", "rejected"]
PRIORITIES = ["high", "medium", "low"]


@router.get("", response_model=list[ApplicationOut])
async def list_applications(db: AsyncSession = Depends(get_db)):
    rows = (
        await db.execute(select(Application).order_by(Application.updated_at.desc()))
    ).scalars().unique().all()
    return [application_to_dict(a) for a in rows]


@router.post("", response_model=ApplicationOut, status_code=201)
async def create_application(body: ApplicationCreate, db: AsyncSession = Depends(get_db)):
    if body.stage not in STAGES:
        raise HTTPException(status_code=400, detail="未知的投递阶段")
    if body.priority not in PRIORITIES:
        raise HTTPException(status_code=400, detail="未知的优先级")
    job = await db.get(Job, body.job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="岗位不存在")
    existing = (
        await db.execute(select(Application).where(Application.job_id == body.job_id))
    ).scalars().first()
    if existing is not None:
        raise HTTPException(status_code=409, detail="该岗位已在投递看板中")
    app = Application(**body.model_dump())
    db.add(app)
    await db.commit()
    await db.refresh(app)
    app = (
        await db.execute(select(Application).where(Application.id == app.id))
    ).scalars().unique().one()
    return application_to_dict(app)


@router.patch("/{application_id}", response_model=ApplicationOut)
async def update_application(application_id: int, body: ApplicationUpdate, db: AsyncSession = Depends(get_db)):
    app = await db.get(Application, application_id)
    if app is None:
        raise HTTPException(status_code=404, detail="投递记录不存在")
    data = body.model_dump(exclude_unset=True)
    if "stage" in data and data["stage"] not in STAGES:
        raise HTTPException(status_code=400, detail="未知的投递阶段")
    if "priority" in data and data["priority"] not in PRIORITIES:
        raise HTTPException(status_code=400, detail="未知的优先级")
    for key, value in data.items():
        setattr(app, key, value)
    await db.commit()
    app = (
        await db.execute(select(Application).where(Application.id == application_id))
    ).scalars().unique().one()
    return application_to_dict(app)


@router.delete("/{application_id}", status_code=204)
async def delete_application(application_id: int, db: AsyncSession = Depends(get_db)):
    app = await db.get(Application, application_id)
    if app is None:
        raise HTTPException(status_code=404, detail="投递记录不存在")
    await db.delete(app)
    await db.commit()