from app.services import text as T


def test_skill_extraction_boundaries():
    skills = T.extract_skills("熟悉 JavaScript 与 TypeScript，了解 Java，平时用 Python3 写服务")
    assert "JavaScript" in skills and "Java" in skills and "Python" in skills
    assert "TypeScript" in skills
    # "Java" must not be counted inside "JavaScript"
    assert skills["Java"]["hits"] == 1


def test_audit_dimensions_sum_to_100():
    parsed = T.parse_resume("张三\n电话 13800000000\n邮箱 a@b.com\n")
    audit = T.audit_resume("张三\n电话 13800000000\n邮箱 a@b.com\n", parsed)
    assert len(audit["dimensions"]) == 8
    assert sum(d["max"] for d in audit["dimensions"]) == 100
    assert audit["score"] == round(sum(d["score"] for d in audit["dimensions"]))
    assert audit["issues"]  # empty resume should have issues


def test_job_parsing_required_vs_bonus():
    job = "任职要求：熟悉 Python、FastAPI、MySQL；了解 Kubernetes、LangGraph 者优先。"
    parsed = T.parse_job(job)
    assert "Python" in parsed["required"]
    assert "Kubernetes" in parsed["bonus"]
    assert "Kubernetes" not in parsed["required"]


def test_match_prefers_relevant_resume():
    good = "熟练使用 Python、FastAPI、MySQL、Redis、Docker、Linux、Git，并有 LangGraph 项目经验。"
    weak = "熟练使用 HTML、CSS、JavaScript、React、Vue。"
    job = "任职要求：熟悉 Python、FastAPI、MySQL、Redis、Docker、Linux、Git；了解 LangGraph 者优先。"
    good_match = T.match_resume_job(good, job)
    weak_match = T.match_resume_job(weak, job)
    assert good_match["score"] > weak_match["score"]
    assert good_match["score"] >= 80
    assert "Python" in good_match["matched_required"]


def test_interview_questions_cover_categories():
    resume = T.parse_resume("项目经历\n- 主导后端接口重构，接口耗时降低 40%\n- 使用 Redis 优化缓存，命中率提升到 90%")
    job = {"company": "A", "title": "Python 后端"}
    match = {"matched_required": ["Python", "Redis"], "missing_required": ["Kubernetes"]}
    qs = T.build_interview_questions(resume, job, match)
    assert len(qs) >= 8
    cats = {q["category"] for q in qs}
    assert {"项目深挖", "技术基础", "行为面试", "反问环节"} <= cats
    assert all(q["hint"] for q in qs)