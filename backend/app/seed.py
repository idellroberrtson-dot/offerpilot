"""Demo dataset + `python -m app.seed` entry point.

The dataset is fictional (persona「林知远」, made-up companies) and designed to show
every surface of the product: two resumes with different quality, five JDs across
tracks, a populated application kanban, interview questions and agent run traces.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select

from .agents.orchestrator import create_run, execute_run
from .database import SessionLocal, init_db
from .models import Application, Job, Resume
from .services.text import parse_job, parse_resume

DEMO_RESUME_AI = """林知远
求职意向：AI Agent 后端开发工程师 / Python 后端开发
手机：138-0013-8000 | 邮箱：linzhiyuan.dev@example.com | GitHub：github.com/linzhiyuan-dev | 博客：linzhiyuan.dev

个人简介
西安工程大学计算机科学与技术专业 2027 届本科生，主攻 Python 后端与 AI Agent 工程化。熟练使用 FastAPI、SQLAlchemy、Redis、MySQL 与 LangGraph，主导过多智能体求职平台与 RAG 知识库项目的后端设计与落地，习惯用数据指标验证优化效果，可全栈交付。

教育背景
2023.09 - 2027.06  西安工程大学  计算机科学与技术  本科
核心课程：数据结构与算法、操作系统、计算机网络、数据库原理、软件工程
GPA 3.6/4.0，校级一等奖学金

专业技能
- 语言：Python、Java、SQL、TypeScript，熟悉 Linux Shell 与 Git
- 后端：FastAPI、SQLAlchemy 2.0、Pydantic、Spring Boot、RESTful API、gRPC、微服务
- AI / Agent：LangChain、LangGraph、RAG、Prompt 工程、Function Calling、多智能体协作、vLLM
- 数据与中间件：MySQL、Redis、Qdrant、Elasticsearch、RocketMQ
- 工程化：Docker、Docker Compose、GitHub Actions、Nginx、pytest

实习经历
2026.07 - 2026.09  星云智能  后端开发实习生
- 主导内部知识库问答服务的检索链路重构，引入混合检索与 Rerank，Top-5 召回命中率从 62% 提升至 84%
- 设计并实现异步任务队列与重试补偿机制，文档解析吞吐从 8 篇/秒提升到 26 篇/秒
- 编写 120+ 单元测试与集成测试用例，核心模块测试覆盖率达到 85%，上线后 P1 故障清零

项目经历
多智能体求职工作台 OfferPilot（个人项目）
- 设计 5 个职责分离的智能体（简历诊断、岗位匹配、简历定制、面试教练、策略规划），基于 LangGraph 编排状态与共享上下文
- 实现 FastAPI 异步接口与 SQLAlchemy 2.0 异步 ORM，使用 SSE 将 Agent 执行轨迹实时推送到前端，单次全流程评审耗时 1.8 秒
- 构建可解释的匹配算法：结合技能词库、必备/加分权重与方向相关度，为简历与 JD 输出 4 维匹配分与差距建议
- 使用 React + TypeScript 实现 Apple 风格前端，支持简历解析、投递看板拖拽与面试题库管理

分布式日志检索平台（课程项目）
- 基于 Elasticsearch + IK 分词搭建日志检索服务，设计倒排索引映射与冷热数据分层，10 万条日志查询平均耗时 120ms
- 使用 Redis 实现热点查询缓存与分布式锁，缓存命中率达到 91%

获奖情况
- 2026 年全国大学生服务外包创新创业大赛 省级二等奖
- 2025 年蓝桥杯 Java 程序设计 省级三等奖
"""

DEMO_RESUME_FE = """林知远
电话：138-0013-8000 邮箱：linzhiyuan.dev@example.com
求职意向：前端开发 / 全栈开发

教育背景
西安工程大学 计算机科学与技术 本科 2023.09-2027.06

专业技能
- 前端：JavaScript、TypeScript、React、Vite、HTML、CSS、Tailwind CSS
- 后端：Python、FastAPI、Node.js、SQL、MySQL、Redis
- 工具：Git、Docker、Linux

项目经历
个人博客系统
- 负责前端页面开发与组件封装
- 参与接口联调与上线部署
校园二手交易平台
- 负责商品列表、详情页与即时聊天模块
- 使用 React 与 TypeScript 重构旧页面
- 参与数据库表设计
"""

DEMO_JOBS = [
    {
        "company": "星云智能",
        "title": "AI Agent 后端开发工程师（校招）",
        "location": "西安",
        "salary": "15-25K · 14薪",
        "description": """岗位职责：
1. 负责 AI Agent 平台的支撑服务设计与开发，包括任务编排、工具调用、记忆与评测模块；
2. 基于 FastAPI 构建高性能异步 API，使用 SQLAlchemy 2.0 管理数据访问层，保障接口的稳定性与可观测性；
3. 参与 RAG 检索链路与 Prompt 工程迭代，推动 LangGraph 多智能体工作流在生产环境落地；
4. 使用 Docker、Redis、MySQL、Qdrant 完成服务部署、缓存与向量检索优化。

任职要求：
1. 2027 届本科及以上学历，计算机相关专业，可实习 6 个月以上；
2. 熟悉 Python，掌握 FastAPI 或同类异步 Web 框架，理解 asyncio 并发模型；
3. 熟悉 MySQL 与 Redis，具备索引优化与缓存设计经验；
4. 了解大模型、RAG、Agent、LangChain 或 LangGraph，有 Function Calling、多智能体项目经验；
5. 熟悉 Linux、Git、Docker，具备良好的工程习惯与单元测试意识；
6. 有开源项目、技术博客或 AI 应用竞赛经验者加分；
7. 了解 Kubernetes、vLLM 推理部署、MCP 协议者优先。""",
    },
    {
        "company": "远山数据",
        "title": "Python 后端开发工程师（校招）",
        "location": "成都",
        "salary": "12-18K",
        "description": """岗位职责：
- 负责数据服务平台后端开发，参与 API 网关、任务调度与权限系统建设；
- 编写高质量 Python 代码，使用 Django 或 Flask 构建服务，设计 RESTful API；
- 使用 MySQL、Redis、消息队列（RocketMQ / Kafka）支撑高并发业务；
- 参与微服务拆分与 Docker、Kubernetes 化部署。

任职要求：
1. 2026/2027 届本科及以上，计算机、软件工程相关专业；
2. 扎实的 Python 基础，熟悉 Django 或 Flask 框架，了解 FastAPI 优先；
3. 掌握 MySQL、Redis、数据结构与算法，具备 SQL 优化经验；
4. 熟悉 Linux、Git、Docker，了解 CI/CD 流程；
5. 具备良好的沟通协作与项目管理能力，有大规模分布式系统经验者加分。""",
    },
    {
        "company": "云帆智能",
        "title": "全栈开发工程师（AI 应用方向）",
        "location": "西安",
        "salary": "10-15K",
        "description": """岗位职责：
1. 负责 AI 应用的前后端开发，使用 React + TypeScript 构建交互界面；
2. 使用 Python 或 Node.js 开发后端接口，对接大模型 API；
3. 参与 RAG 知识库、Agent 工作流等应用场景的落地；
4. 与产品、设计协作，持续优化用户体验。

任职要求：
- 熟悉 React、TypeScript、HTML、CSS，具备组件化开发经验；
- 熟悉 Python 或 Node.js，了解 FastAPI、RESTful API；
- 了解大模型应用、Prompt 工程或 Agent 优先；
- 熟悉 Git、Linux，有 Docker 使用经验；
- 良好的沟通协作能力与自我驱动力，有上线作品者加分。""",
    },
    {
        "company": "岚图数科",
        "title": "AI 应用开发工程师（校招）",
        "location": "上海",
        "salary": "18-28K · 15薪",
        "description": """岗位职责：
1. 负责企业级 AI 应用的后端研发，包括 Agent 编排、工具平台与评测体系；
2. 基于 Python、FastAPI 构建微服务，使用 PostgreSQL、Redis、Elasticsearch 存储与检索数据；
3. 参与大模型 RAG 链路建设与 Prompt 工程优化，探索多智能体协作范式；
4. 参与 Kubernetes 化部署与 CI/CD 流程建设。

任职要求：
1. 2027 届本科及以上学历，计算机相关专业；
2. 精通 Python，熟悉 FastAPI、SQLAlchemy、Pydantic，理解高并发与分布式系统设计；
3. 熟悉 MySQL 或 PostgreSQL、Redis、Elasticsearch，具备向量检索或 Milvus 使用经验；
4. 了解大模型、RAG、Agent、LangChain、LangGraph、MCP，有实际项目落地经验；
5. 熟悉 Docker、Kubernetes、Linux、Git，具备良好的系统设计能力与沟通协作能力；
6. 有大模型应用竞赛、开源贡献或技术博客者加分。""",
    },
    {
        "company": "青禾科技",
        "title": "后端开发实习生（Python）",
        "location": "西安",
        "salary": "180-260元/天",
        "description": """岗位职责：
1. 参与公司 SaaS 产品后端接口开发与维护；
2. 在导师指导下编写 Python 业务代码，使用 Flask 或 FastAPI 完成 CRUD 与报表功能；
3. 参与 MySQL 表结构设计与慢查询优化，使用 Redis 做缓存；
4. 编写接口文档与单元测试。

任职要求：
1. 本科及以上在校生，计算机相关专业，每周可到岗 4 天以上；
2. 熟悉 Python 基础语法，了解 Flask 或 FastAPI；
3. 了解 MySQL、Redis、Linux、Git；
4. 具备良好的学习能力与沟通协作能力。""",
    },
]


def _enrich_resume(content: str) -> dict:
    parsed = parse_resume(content)
    return parsed


async def load_demo() -> dict:
    """Insert demo data and run a few real agent pipelines. No-op when data already exists."""
    async with SessionLocal() as db:
        count = (await db.execute(select(func.count()).select_from(Resume))).scalar_one()
        if count:
            return {"loaded": False, "message": "数据库已有简历数据，未重复载入示例数据"}

        r1 = Resume(title="林知远 · AI Agent 后端（主简历）", content=DEMO_RESUME_AI, parsed=_enrich_resume(DEMO_RESUME_AI))
        r2 = Resume(title="林知远 · 前端 / 全栈开发", content=DEMO_RESUME_FE, parsed=_enrich_resume(DEMO_RESUME_FE))
        db.add_all([r1, r2])
        await db.flush()

        jobs: list[Job] = []
        for item in DEMO_JOBS:
            j = Job(
                company=item["company"],
                title=item["title"],
                location=item["location"],
                salary=item["salary"],
                description=item["description"],
                parsed=parse_job(item["description"], item["title"]),
            )
            db.add(j)
            jobs.append(j)
        await db.flush()

        now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
        apps = [
            Application(job_id=jobs[0].id, resume_id=r1.id, stage="interview", priority="high", next_action="准备二面：复盘多智能体编排项目的取舍", next_action_at=now + timedelta(days=1, hours=2), notes="一面反馈：项目经历不错，算法题需加强。"),
            Application(job_id=jobs[1].id, resume_id=r1.id, stage="applied", priority="medium", next_action="跟进简历筛选进度", next_action_at=now + timedelta(days=3), notes="已通过内推投递。"),
            Application(job_id=jobs[2].id, resume_id=r1.id, stage="assessment", priority="high", next_action="完成在线测评（编程题 2 道 + 性格测评）", next_action_at=now + timedelta(days=2), notes="测评链接已发邮箱。"),
            Application(job_id=jobs[3].id, resume_id=r1.id, stage="offer", priority="high", next_action=None, next_action_at=None, notes="口头 Offer，等待三方流程。"),
            Application(job_id=jobs[4].id, resume_id=r2.id, stage="wishlist", priority="low", next_action="定制前端版简历后投递", next_action_at=now + timedelta(days=5), notes=None),
        ]
        db.add_all(apps)
        await db.commit()
        job_ids = [j.id for j in jobs]
        r1_id, r2_id = r1.id, r2.id

    # Run real pipelines so every widget has authentic agent output.
    pipelines = [
        ("full_review", r1_id, job_ids[0]),
        ("full_review", r1_id, job_ids[1]),
        ("full_review", r2_id, job_ids[2]),
        ("job_match", r1_id, job_ids[3]),
        ("resume_audit", r2_id, None),
        ("job_match", r2_id, job_ids[4]),
    ]
    for kind, resume_id, job_id in pipelines:
        async with SessionLocal() as db:
            run = await create_run(db, kind, resume_id, job_id)
            run_id = run.id
        await execute_run(run_id)

    return {"loaded": True, "message": "示例数据已载入", "resumes": 2, "jobs": len(job_ids), "applications": 5, "runs": len(pipelines)}


async def _main() -> None:
    await init_db()
    result = await load_demo()
    print(result)


if __name__ == "__main__":
    asyncio.run(_main())