from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models import InterviewQuestion
from ..schemas import QuestionOut, QuestionUpdate

router = APIRouter(prefix="/api/questions", tags=["interviews"])


@router.get("", response_model=list[QuestionOut])
async def list_questions(job_id: int | None = None, resume_id: int | None = None, db: AsyncSession = Depends(get_db)):
    stmt = select(InterviewQuestion).order_by(InterviewQuestion.job_id, InterviewQuestion.id)
    if job_id is not None:
        stmt = stmt.where(InterviewQuestion.job_id == job_id)
    if resume_id is not None:
        stmt = stmt.where(InterviewQuestion.resume_id == resume_id)
    rows = (await db.execute(stmt)).scalars().all()
    return rows


@router.patch("/{question_id}", response_model=QuestionOut)
async def update_question(question_id: int, body: QuestionUpdate, db: AsyncSession = Depends(get_db)):
    question = await db.get(InterviewQuestion, question_id)
    if question is None:
        raise HTTPException(status_code=404, detail="题目不存在")
    question.mastered = body.mastered
    await db.commit()
    await db.refresh(question)
    return question