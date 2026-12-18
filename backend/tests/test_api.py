import asyncio
import os
import pathlib

TEST_DB = pathlib.Path(__file__).resolve().parent / "test_offerpilot.db"
if TEST_DB.exists():
    TEST_DB.unlink()
os.environ["OFFERPILOT_DATABASE_URL"] = f"sqlite+aiosqlite:///{TEST_DB}"

import httpx  # noqa: E402
import pytest  # noqa: E402

from app.main import app  # noqa: E402

RESUME_TEXT = """张三
求职意向：后端开发工程师
手机：139-0000-0000 | 邮箱：zhangsan@example.com |  GitHub：github.com/zhangsan

个人简介
计算机专业本科应届生，熟悉 Python 与 FastAPI，参与过两个后端项目的设计与落地，注重工程质量与数据结果。

教育背景
2023.09 - 2027.06  某某大学  计算机科学与技术  本科

专业技能
- Python、Java、FastAPI、SQLAlchemy、MySQL、Redis、Docker、Linux、Git

项目经历
- 主导日志检索服务开发，使用 Elasticsearch 与 Redis，使查询平均耗时降低 40%
- 设计异步任务队列，将任务吞吐提升 3 倍

实习经历
- 负责一个很普通的接口开发工作，参与需求评审
"""

JOB_TEXT = """岗位职责：
负责后端服务开发，使用 Python、FastAPI 构建异步接口，使用 MySQL、Redis 存储数据。
任职要求：
1. 熟悉 Python、FastAPI、MySQL、Redis；
2. 熟悉 Docker、Linux、Git；
3. 了解 Kubernetes、LangGraph 者优先。"""


def run(coro):
    return asyncio.run(coro)


async def _client():
    transport = httpx.ASGITransport(app=app)
    return httpx.AsyncClient(transport=transport, base_url="http://test")


async def _with_app(fn):
    async with app.router.lifespan_context(app):
        async with await _client() as client:
            return await fn(client)


def test_health():
    async def scenario(client):
        r = await client.get("/api/health")
        assert r.status_code == 200
        body = r.json()
        assert body["status"] == "ok"
        assert body["llm_mode"] in ("local", "llm")

    assert run(_with_app(scenario)) is None or True


def test_resume_audit_pipeline():
    async def scenario(client):
        created = await client.post("/api/resumes", json={"title": "测试简历", "content": RESUME_TEXT})
        assert created.status_code == 201, created.text
        resume = created.json()
        assert resume["parsed"]["stats"]["skill_count"] >= 8

        started = await client.post("/api/agents/runs", json={"kind": "resume_audit", "resume_id": resume["id"]})
        assert started.status_code == 202, started.text
        run_id = started.json()["id"]

        detail = await client.get(f"/api/agents/runs/{run_id}")
        assert detail.status_code == 200
        data = detail.json()
        assert data["status"] == "completed", data
        assert len(data["steps"]) == 1
        step = data["steps"][0]
        assert step["agent_key"] == "resume_analyst"
        assert step["status"] == "completed"
        audit = step["detail"]["audit"]
        assert 0 <= audit["score"] <= 100
        assert len(audit["dimensions"]) == 8
        assert sum(d["max"] for d in audit["dimensions"]) == 100

        refreshed = (await client.get(f"/api/resumes/{resume['id']}")).json()
        assert refreshed["ats_score"] == audit["score"]

    run(_with_app(scenario))


def test_full_review_pipeline():
    async def scenario(client):
        resume = (await client.post("/api/resumes", json={"title": "全流程简历", "content": RESUME_TEXT})).json()
        job = (
            await client.post(
                "/api/jobs",
                json={"company": "测试公司", "title": "Python 后端开发", "description": JOB_TEXT, "location": "西安"},
            )
        ).json()
        assert "Python" in job["parsed"]["required"]

        started = await client.post(
            "/api/agents/runs", json={"kind": "full_review", "resume_id": resume["id"], "job_id": job["id"]}
        )
        assert started.status_code == 202
        run_id = started.json()["id"]
        assert started.json()["status"] in ("queued", "running", "completed")

        data = (await client.get(f"/api/agents/runs/{run_id}")).json()
        assert data["status"] == "completed", data
        assert [s["agent_key"] for s in data["steps"]] == [
            "resume_analyst",
            "job_matcher",
            "resume_tailor",
            "interview_coach",
            "action_planner",
        ]
        assert all(s["status"] == "completed" and s["summary"] for s in data["steps"])
        agents = data["output"]["agents"]
        assert agents["resume_analyst"]["audit"]["score"] >= 60
        assert len(agents["job_matcher"]["match"]["dimensions"]) == 4
        assert agents["resume_tailor"]["bullet_rewrites"]
        assert agents["action_planner"]["readiness_score"] > 0
        assert data["output"]["summary"]["match_score"] == agents["job_matcher"]["match"]["score"]

        questions = (await client.get(f"/api/questions?job_id={job['id']}")).json()
        assert len(questions) >= 8
        categories = {q["category"] for q in questions}
        assert "项目深挖" in categories and "技术基础" in categories and "反问环节" in categories

        job_after = (await client.get(f"/api/jobs/{job['id']}")).json()
        assert job_after["parsed"]["last_match"]["score"] >= 0

        # rerun preserves mastery flags
        q0 = questions[0]
        patched = await client.patch(f"/api/questions/{q0['id']}", json={"mastered": True})
        assert patched.status_code == 200 and patched.json()["mastered"] is True

        rerun = await client.post(
            "/api/agents/runs", json={"kind": "full_review", "resume_id": resume["id"], "job_id": job["id"]}
        )
        rerun_data = (await client.get(f"/api/agents/runs/{rerun.json()['id']}")).json()
        assert rerun_data["status"] == "completed"
        questions_after = (await client.get(f"/api/questions?job_id={job['id']}")).json()
        assert any(q["mastered"] for q in questions_after)

    run(_with_app(scenario))


def test_applications_flow_and_dashboard():
    async def scenario(client):
        job = (
            await client.post(
                "/api/jobs", json={"company": "看板公司", "title": "后端工程师", "description": JOB_TEXT}
            )
        ).json()
        created = await client.post("/api/applications", json={"job_id": job["id"], "stage": "wishlist", "priority": "high"})
        assert created.status_code == 201, created.text
        app_id = created.json()["id"]
        assert created.json()["job"]["company"] == "看板公司"

        dup = await client.post("/api/applications", json={"job_id": job["id"]})
        assert dup.status_code == 409

        patched = await client.patch(f"/api/applications/{app_id}", json={"stage": "interview", "next_action": "模拟面试"})
        assert patched.status_code == 200
        assert patched.json()["stage"] == "interview"

        bad = await client.patch(f"/api/applications/{app_id}", json={"stage": "unknown"})
        assert bad.status_code == 400

        dash = (await client.get("/api/dashboard")).json()
        assert dash["stats"]["job_count"] >= 1
        assert any(s["count"] >= 1 for s in dash["stages"])

    run(_with_app(scenario))


def test_upload_txt_and_validation():
    async def scenario(client):
        files = {"file": ("my_resume.txt", RESUME_TEXT.encode("utf-8"), "text/plain")}
        uploaded = await client.post("/api/resumes/upload", files=files, data={"title": "上传简历"})
        assert uploaded.status_code == 201, uploaded.text
        assert uploaded.json()["file_name"] == "my_resume.txt"
        assert uploaded.json()["parsed"]["contact"]["email"] == "zhangsan@example.com"

        bad = await client.post("/api/agents/runs", json={"kind": "full_review", "resume_id": uploaded.json()["id"]})
        assert bad.status_code == 400

        unknown = await client.post("/api/agents/runs", json={"kind": "nope"})
        assert unknown.status_code == 400

        catalog = (await client.get("/api/agents/catalog")).json()
        assert len(catalog["agents"]) == 5
        assert len(catalog["kinds"]) == 3

    run(_with_app(scenario))