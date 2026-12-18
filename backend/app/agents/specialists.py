from __future__ import annotations

from typing import Any

from sqlalchemy import select

from ..models import InterviewQuestion, Job, Resume
from ..services.text import (
    audit_resume,
    build_action_plan,
    build_interview_questions,
    build_tailor,
    category_coverage,
    match_resume_job,
    parse_job,
    parse_resume,
)
from .base import AgentContext, AgentOutput, BaseAgent


class ResumeAnalystAgent(BaseAgent):
    key = "resume_analyst"
    name = "简历诊断师"
    role = "Resume Analyst"
    description = "解析简历结构，从 8 个维度打分并定位最影响筛选通过率的问题。"
    icon = "doc"

    async def run(self, ctx: AgentContext) -> AgentOutput:
        resume = ctx.resume or {}
        content = resume.get("content", "")
        parsed = parse_resume(content)
        audit = audit_resume(content, parsed)
        ctx.shared["resume_parsed"] = parsed
        ctx.shared["audit"] = audit

        if ctx.session is not None and resume.get("id"):
            row = await ctx.session.get(Resume, resume["id"])
            if row is not None:
                enriched = dict(parsed)
                enriched["audit"] = audit
                enriched["category_coverage"] = category_coverage(parsed["skills"])
                row.parsed = enriched
                row.ats_score = audit["score"]

        high = sum(1 for i in audit["issues"] if i["severity"] == "high")
        title = f"诊断《{resume.get('title', '简历')}》：{audit['score']} 分 · {audit['grade']}"
        summary = f"8 个维度评分 {audit['score']}/100，发现 {len(audit['issues'])} 个问题（高优先级 {high} 个）。"
        detail: dict[str, Any] = {
            "audit": audit,
            "skills_by_category": category_coverage(parsed["skills"]),
            "parsed": {
                "contact": parsed["contact"],
                "section_keys": parsed["section_keys"],
                "stats": parsed["stats"],
            },
        }
        return AgentOutput(title=title, summary=summary, detail=detail)


class JobMatcherAgent(BaseAgent):
    key = "job_matcher"
    name = "岗位匹配官"
    role = "Job Matcher"
    description = "拆解 JD 的必备与加分技能，与简历逐项比对，给出匹配分和差距清单。"
    icon = "target"
    requires_job = True

    async def run(self, ctx: AgentContext) -> AgentOutput:
        job = ctx.job or {}
        resume = ctx.resume or {}
        jp = shared_job_parsed(ctx)
        match = match_resume_job(resume.get("content", ""), job.get("description", ""), jp)
        ctx.shared["job_parsed"] = jp
        ctx.shared["match"] = match

        if ctx.session is not None and job.get("id"):
            row = await ctx.session.get(Job, job["id"])
            if row is not None:
                enriched = dict(jp)
                enriched["last_match"] = {
                    "resume_id": resume.get("id"),
                    "resume_title": resume.get("title"),
                    "score": match["score"],
                    "verdict": match["verdict"],
                    "tone": match["tone"],
                    "summary": match["summary"],
                    "coverage": match["coverage"],
                    "dimensions": match["dimensions"],
                    "matched": match["matched"],
                    "gaps": match["gaps"],
                    "matched_required": match["matched_required"],
                    "missing_required": match["missing_required"],
                    "matched_bonus": match["matched_bonus"],
                    "missing_bonus": match["missing_bonus"],
                }
                row.parsed = enriched

        title = f"匹配《{job.get('title', '岗位')}》@ {job.get('company', '')}：{match['score']} 分"
        summary = f"{match['verdict']}。{match['summary']}"
        detail: dict[str, Any] = {"job_profile": jp, "match": match}
        return AgentOutput(title=title, summary=summary, detail=detail)


class ResumeTailorAgent(BaseAgent):
    key = "resume_tailor"
    name = "简历定制师"
    role = "Resume Tailor"
    description = "针对目标 JD 重写职业概述、经历要点与关键词布局，并说明每处修改的理由。"
    icon = "wand"
    requires_job = True

    async def run(self, ctx: AgentContext) -> AgentOutput:
        resume = ctx.resume or {}
        job = ctx.job or {}
        shared = ctx.shared
        resume_parsed = shared.get("resume_parsed") or parse_resume(resume.get("content", ""))
        audit = shared.get("audit") or audit_resume(resume.get("content", ""), resume_parsed)
        match = shared.get("match") or match_resume_job(resume.get("content", ""), job.get("description", ""), shared.get("job_parsed"))
        tailor = build_tailor(resume.get("content", ""), resume_parsed, audit, job, match)

        tokens = 0
        if ctx.llm is not None and ctx.llm.enabled:
            result = await ctx.llm.try_chat(
                "你是一位资深技术简历顾问。只输出一个 JSON 对象，不要 markdown 代码块。",
                "请润色以下简历定制建议中的 summary_rewrite 与 bullet_rewrites[*].rewritten，保持事实不编造、不改变原意，"
                "对缺失的数据用 <填入真实比例> 这类占位符表示。输出 JSON：{\"summary_rewrite\": str, \"bullet_rewrites\": [{\"original\": str, \"rewritten\": str, \"why\": str}]}。\n\n"
                f"岗位：{job.get('company')} {job.get('title')}\nJD 技能：{', '.join(match.get('matched_required', []) + match.get('missing_required', []))}\n"
                f"现有建议：{tailor}\n简历要点：{[b['text'] for b in resume_parsed.get('bullets', [])][:8]}",
                temperature=0.4,
            )
            if result is not None:
                tokens = result.tokens
                try:
                    import json

                    polished = json.loads(result.text.strip().strip("`").removeprefix("json"))
                    if isinstance(polished.get("summary_rewrite"), str) and polished["summary_rewrite"].strip():
                        tailor["summary_rewrite"] = polished["summary_rewrite"].strip()
                    if isinstance(polished.get("bullet_rewrites"), list) and polished["bullet_rewrites"]:
                        merged = []
                        for item in polished["bullet_rewrites"][:3]:
                            if isinstance(item, dict) and item.get("rewritten"):
                                merged.append(
                                    {
                                        "original": str(item.get("original", "")),
                                        "rewritten": str(item.get("rewritten", "")),
                                        "why": str(item.get("why", "LLM 润色")),
                                        "target_keyword": tailor["bullet_rewrites"][len(merged)]["target_keyword"] if len(merged) < len(tailor["bullet_rewrites"]) else "",
                                        "metric_hint": "与 JD 对齐的技术指标",
                                    }
                                )
                        if merged:
                            tailor["bullet_rewrites"] = merged
                    tailor["llm_used"] = True
                except Exception:
                    pass

        shared["tailor"] = tailor
        title = f"定制简历以匹配 {job.get('company', '')} · {job.get('title', '')}"
        summary = tailor["summary"]
        return AgentOutput(title=title, summary=summary, detail=tailor, tokens=tokens)


class InterviewCoachAgent(BaseAgent):
    key = "interview_coach"
    name = "面试教练"
    role = "Interview Coach"
    description = "结合简历经历与 JD 要求，生成分类型面试题、答题框架和证据锚点。"
    icon = "mic"
    requires_job = True

    async def run(self, ctx: AgentContext) -> AgentOutput:
        resume = ctx.resume or {}
        job = ctx.job or {}
        shared = ctx.shared
        resume_parsed = shared.get("resume_parsed") or parse_resume(resume.get("content", ""))
        job_parsed = shared.get("job_parsed") or parse_job(job.get("description", ""), job.get("title", ""))
        match = shared.get("match") or match_resume_job(resume.get("content", ""), job.get("description", ""), job_parsed)
        questions = build_interview_questions(resume_parsed, job, match)
        shared["questions"] = questions

        saved = 0
        if ctx.session is not None and job.get("id"):
            # preserve mastery flags for questions that are still generated
            existing = (
                await ctx.session.execute(
                    select(InterviewQuestion).where(
                        InterviewQuestion.job_id == job["id"],
                        InterviewQuestion.resume_id == resume.get("id"),
                    )
                )
            ).scalars().all()
            mastered_texts = {q.question for q in existing if q.mastered}
            for q in existing:
                await ctx.session.delete(q)
            for q in questions:
                ctx.session.add(
                    InterviewQuestion(
                        job_id=job["id"],
                        resume_id=resume.get("id"),
                        run_id=ctx.run_id,
                        category=q["category"],
                        question=q["question"],
                        hint=q["hint"],
                        evidence=q.get("evidence"),
                        difficulty=q["difficulty"],
                        mastered=q["question"] in mastered_texts,
                    )
                )
                saved += 1

        by_cat: dict[str, int] = {}
        for q in questions:
            by_cat[q["category"]] = by_cat.get(q["category"], 0) + 1
        title = f"为 {job.get('company', '')} · {job.get('title', '')} 生成 {len(questions)} 道面试题"
        summary = "覆盖 " + "、".join(f"{k} {v} 题" for k, v in by_cat.items()) + "。"
        detail: dict[str, Any] = {"questions": questions, "by_category": by_cat, "saved": saved}
        return AgentOutput(title=title, summary=summary, detail=detail)


class ActionPlannerAgent(BaseAgent):
    key = "action_planner"
    name = "求职策略师"
    role = "Action Planner"
    description = "汇总前序智能体的结论，计算就绪度并排出 7 天行动计划与风险提示。"
    icon = "compass"
    requires_job = True

    async def run(self, ctx: AgentContext) -> AgentOutput:
        job = ctx.job or {}
        shared = ctx.shared
        resume_parsed = shared.get("resume_parsed") or parse_resume((ctx.resume or {}).get("content", ""))
        audit = shared.get("audit") or audit_resume((ctx.resume or {}).get("content", ""), resume_parsed)
        match = shared.get("match") or match_resume_job((ctx.resume or {}).get("content", ""), job.get("description", ""), shared.get("job_parsed"))
        tailor = shared.get("tailor") or build_tailor((ctx.resume or {}).get("content", ""), resume_parsed, audit, job, match)
        questions = shared.get("questions") or []
        plan = build_action_plan(audit, match, tailor, questions, job)
        shared["plan"] = plan

        risk = plan["risks"][0] if plan["risks"] else ""
        first = plan["priorities"][0]["title"] if plan["priorities"] else "保持当前节奏"
        title = f"综合就绪度 {plan['readiness_score']}%"
        summary = f"第一优先级：{first}。{risk}"
        detail: dict[str, Any] = plan
        return AgentOutput(title=title, summary=summary, detail=detail)


def shared_job_parsed(ctx: AgentContext) -> dict[str, Any]:
    job = ctx.job or {}
    existing = ctx.shared.get("job_parsed")
    if existing:
        return existing
    return parse_job(job.get("description", ""), job.get("title", ""))


AGENT_CLASSES: dict[str, type[BaseAgent]] = {
    cls.key: cls for cls in [ResumeAnalystAgent, JobMatcherAgent, ResumeTailorAgent, InterviewCoachAgent, ActionPlannerAgent]
}

AGENT_CATALOG: list[dict[str, str]] = [
    {
        "key": cls.key,
        "name": cls.name,
        "role": cls.role,
        "description": cls.description,
        "icon": cls.icon,
    }
    for cls in AGENT_CLASSES.values()
]