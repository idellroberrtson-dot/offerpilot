from __future__ import annotations

import io

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models import Application, InterviewQuestion, Resume
from ..schemas import ResumeCreate, ResumeOut, ResumeUpdate
from ..serializers import resume_to_dict
from ..services.text import category_coverage, parse_resume

router = APIRouter(prefix="/api/resumes", tags=["resumes"])

MAX_UPLOAD_BYTES = 5 * 1024 * 1024


def _extract_text(file_name: str, data: bytes) -> str:
    lower = file_name.lower()
    if lower.endswith(".pdf"):
        try:
            from pypdf import PdfReader

            reader = PdfReader(io.BytesIO(data))
            return "\n".join((page.extract_text() or "") for page in reader.pages).strip()
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=400, detail=f"PDF 解析失败：{exc}") from exc
    if lower.endswith(".docx"):
        try:
            import docx

            document = docx.Document(io.BytesIO(data))
            return "\n".join(p.text for p in document.paragraphs).strip()
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=400, detail=f"DOCX 解析失败：{exc}") from exc
    if lower.endswith((".txt", ".md", ".markdown")):
        return data.decode("utf-8", errors="ignore").strip()
    raise HTTPException(status_code=400, detail="仅支持 .pdf / .docx / .txt / .md 文件")


def _enrich_parsed(content: str) -> dict:
    parsed = parse_resume(content)
    parsed["category_coverage"] = category_coverage(parsed["skills"])
    return parsed


@router.get("", response_model=list[ResumeOut])
async def list_resumes(db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(select(Resume).order_by(Resume.updated_at.desc()))).scalars().all()
    return rows


@router.post("", response_model=ResumeOut, status_code=201)
async def create_resume(body: ResumeCreate, db: AsyncSession = Depends(get_db)):
    resume = Resume(title=body.title.strip(), content=body.content, parsed=_enrich_parsed(body.content))
    db.add(resume)
    await db.commit()
    await db.refresh(resume)
    return resume


@router.post("/upload", response_model=ResumeOut, status_code=201)
async def upload_resume(
    file: UploadFile = File(...),
    title: str | None = Form(default=None),
    db: AsyncSession = Depends(get_db),
):
    data = await file.read()
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="文件不能超过 5MB")
    content = _extract_text(file.filename or "resume.txt", data)
    if len(content) < 20:
        raise HTTPException(status_code=400, detail="未能从文件中提取到足够的文本，请确认不是扫描件")
    resume = Resume(
        title=(title or (file.filename or "我的简历").rsplit(".", 1)[0])[:120],
        file_name=file.filename,
        content=content,
        parsed=_enrich_parsed(content),
    )
    db.add(resume)
    await db.commit()
    await db.refresh(resume)
    return resume


@router.get("/{resume_id}", response_model=ResumeOut)
async def get_resume(resume_id: int, db: AsyncSession = Depends(get_db)):
    resume = await db.get(Resume, resume_id)
    if resume is None:
        raise HTTPException(status_code=404, detail="简历不存在")
    return resume


@router.patch("/{resume_id}", response_model=ResumeOut)
async def update_resume(resume_id: int, body: ResumeUpdate, db: AsyncSession = Depends(get_db)):
    resume = await db.get(Resume, resume_id)
    if resume is None:
        raise HTTPException(status_code=404, detail="简历不存在")
    if body.title is not None:
        resume.title = body.title.strip()
    if body.content is not None:
        resume.content = body.content
        resume.parsed = _enrich_parsed(body.content)
        resume.ats_score = None  # score is stale until the next audit
    await db.commit()
    await db.refresh(resume)
    return resume


@router.delete("/{resume_id}", status_code=204)
async def delete_resume(resume_id: int, db: AsyncSession = Depends(get_db)):
    resume = await db.get(Resume, resume_id)
    if resume is None:
        raise HTTPException(status_code=404, detail="简历不存在")
    await db.delete(resume)
    await db.commit()