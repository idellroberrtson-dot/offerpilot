<div align="center">

# OfferPilot

**多智能体求职工作台** —— 让每一次投递，都有备而来。

五位各司其职的 AI 智能体接力完成：简历诊断 → 岗位匹配 → 简历定制 → 面试演练 → 投递规划，
所有结论、证据与分数都写入同一个共享上下文，并可逐步回放。

FastAPI · SQLAlchemy 2.0 (async) · Pydantic v2 · SSE 实时推送 · React 18 · TypeScript · Vite

</div>

![OfferPilot 落地页](https://aka.doubaocdn.com/s/VmZEHSNVIQ)

## 它解决什么问题

求职不是"改一次简历、投一百个岗位"，而是一条需要反复迭代的流水线：每投一个岗位，都要重新判断简历与 JD 的差距、
重写对应要点、准备针对性面试题，并跟踪每一个投递的下一步。市面上的工具大多只做其中一环，结论互相割裂。

OfferPilot 把这条流水线做成一个可解释、可回放的多 Agent 系统：

- **无 API Key 也能跑**：内置确定性本地推理引擎（70+ 技术技能词库、8 维 ATS 评分、JD 必备/加分拆解、4 维匹配模型、14 题面试题库、7 天行动计划），同一输入永远得到同一结果，方便测试与复现。
- **有 Key 更好**：设置任意 OpenAI 兼容接口后，简历定制智能体会调用 LLM 润色改写文案；调用失败自动回退本地引擎。
- **过程透明**：每个 Agent 是一个独立步骤，输入、输出、耗时、token 消耗全部落库，并通过 SSE 实时推送到前端时间线，点开任意一步都能看到完整证据。
- **数据属于自己**：默认单文件 SQLite，一键启动，不需要外部服务。

## 界面预览

| 五位智能体，各司其职 | 工作台总览 |
| --- | --- |
| ![智能体名册](https://aka.doubaocdn.com/s/oCUwbDrN3W) | ![工作台总览](https://aka.doubaocdn.com/s/9lPZtUr6mI) |

| 简历中心 · 八维 ATS 诊断 | 智能体轨迹 · 逐步回放 |
| --- | --- |
| ![简历中心](https://aka.doubaocdn.com/s/a5Vv7eun7r) | ![智能体轨迹](https://aka.doubaocdn.com/s/mPzcaNSmML) |

| 岗位匹配 · 技能对照 | 面试教练 · 针对性题库 |
| --- | --- |
| ![岗位匹配](https://aka.doubaocdn.com/s/vX03mLFZns) | ![面试教练](https://aka.doubaocdn.com/s/GjVRUJmcXo) |

投递看板（支持 HTML5 拖拽改阶段）：![投递看板](https://aka.doubaocdn.com/s/z5oOAplnD1)

> 截图均为仓库代码实际运行时的 1440×900@2x 截屏，示例简历与公司均为虚构演示数据。更多截图见 [`docs/screenshots.md`](docs/screenshots.md)。

## 五位智能体

| 步骤 | 名称 | 职责 | 关键产出 |
| --- | --- | --- | --- |
| 1 | **简历诊断师** `resume_analyst` | 解析简历结构，按 8 个维度打分并定位扣分项 | ATS 得分与等级、维度分、带优先级与改法的问题清单、命中技能 |
| 2 | **岗位匹配官** `job_matcher` | 把 JD 拆成必备/加分技能，与简历逐项对照 | 匹配分与结论、4 维匹配分、已命中/缺失技能、一句话建议 |
| 3 | **简历定制师** `resume_tailor` | 针对目标岗位重写职业概述与经历要点 | 概述改写、要点前后对照与理由、待补关键词、需补数字提醒 |
| 4 | **面试教练** `interview_coach` | 结合 JD 要求与简历原文出题 | 项目深挖 / 技术基础 / 行为面试 / 反问环节题目，附 STAR 等答题框架与引用证据 |
| 5 | **求职策略师** `action_planner` | 汇总前四步结论，给出可执行计划 | 就绪度总分与结论、优先级任务、7 天行动计划、风险提醒 |

编排方式（`backend/app/agents/orchestrator.py`）：

```
POST /api/agents/runs  { kind, resume_id, job_id }
        │
        ├─ 创建 AgentRun + 5 条 AgentStep（pending）
        ├─ 按 kind 选择链路：
        │     resume_audit → [resume_analyst]
        │     job_match    → [job_matcher]
        │     full_review  → [resume_analyst, job_matcher, resume_tailor, interview_coach, action_planner]
        │
        ├─ 逐个执行：每个 Agent 用独立数据库 session 读写，
        │   结果写入 AgentStep.output 与 AgentRun.output（共享上下文），
        │   同时向内存 pub/sub broker 发布 step.updated / run.updated / run.finished 事件
        │
        └─ GET /api/agents/runs/{id}/events （SSE）把事件实时推给前端时间线
```

## 快速开始

环境要求：Python 3.11+、Node.js 18+（已在 Python 3.12 / Node 22 验证）。

```bash
git clone https://github.com/idellroberrtson-dot/offerpilot.git
cd offerpilot

# 1) 后端（端口 8000）
cd backend
pip install -r requirements.txt
python -m app.seed                 # 可选：写入虚构示例数据并跑 6 条评审流水线
uvicorn app.main:app --reload --port 8000

# 2) 前端（另开终端）
cd ../frontend
npm install
npm run build                      # 构建产物由 FastAPI 直接托管，访问 http://127.0.0.1:8000
# 或：npm run dev                  # 开发模式，Vite 代理 /api → 127.0.0.1:8000
```

打开 <http://127.0.0.1:8000> 是产品落地页，<http://127.0.0.1:8000/app> 是工作台。
首次打开工作台若没有数据，点侧边栏「载入示例数据」即可（对应 `POST /api/demo/load`）。

### 接入大模型（可选）

```bash
cp backend/.env.example backend/.env
# 填入 OFFERPILOT_LLM_API_KEY / OFFERPILOT_LLM_BASE_URL / OFFERPILOT_LLM_MODEL
```

`GET /api/health` 会返回当前 `llm_mode`（`local` 或 `llm`）。不配置也能完整使用全部功能。

## 功能地图

- **落地页 `/`**：深色 hero + 玻璃质感的评审窗口演示、五位智能体名册（可切换查看各自输出示例）、五步工作流（滚动驱动进度线）、关键指标、能力网格。
- **总览 `/app`**：平均 ATS、在投岗位、面试中、已获 Offer 四张指标卡；求职漏斗；最近评审；技能覆盖六边形雷达；即将到期事项；匹配排行。
- **简历中心 `/app/resumes`**：粘贴文本或上传 `.txt / .md / .pdf / .docx`，自动解析联系方式、模块、技能词与量化统计；左侧列表切换，右侧展示 ATS 环形分、优势标签、八维评分与「问题与改法」。
- **岗位匹配 `/app/jobs`**：添加岗位 JD，自动拆解必备/加分技能；选择简历一键运行「全流程评审」或「仅匹配」；查看匹配分、四维打分、技能对照与结论。
- **投递看板 `/app/applications`**：想投递 → 已投递 → 笔试/测评 → 面试中 → 已获 Offer → 已结束 六列看板，拖拽卡片更新阶段；记录优先级、下一步动作与截止日期，到期高亮。
- **面试教练 `/app/interviews`**：按岗位查看题库，按类别筛选，展开答题框架与引用简历原文的证据，标记「已掌握」并持久化进度。
- **智能体轨迹 `/app/runs`**：所有评审任务列表；详情页展示总分仪表盘、结论、逐步时间线，运行中的任务通过 SSE 实时刷新，任意步骤可展开查看结构化证据。

## API 一览

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/health` | 健康检查，返回 `llm_mode` / `llm_model` |
| POST | `/api/demo/load` | 写入示例数据并执行演示流水线（已有简历时返回 `loaded: false`） |
| GET | `/api/dashboard` | 总览聚合数据 |
| GET / POST | `/api/resumes` | 列表 / 新建（粘贴文本） |
| POST | `/api/resumes/upload` | multipart 上传简历文件（`file`, `title`） |
| GET / PATCH / DELETE | `/api/resumes/{id}` | 详情 / 修改标题内容并重算解析 / 删除 |
| GET / POST | `/api/jobs` | 岗位列表 / 新建（自动解析 JD） |
| GET / DELETE | `/api/jobs/{id}` | 岗位详情 / 删除 |
| GET / POST / PATCH / DELETE | `/api/applications` | 投递记录；重复岗位返回 409，非法阶段返回 400 |
| GET | `/api/questions?job_id=&resume_id=` | 面试题列表 |
| PATCH | `/api/questions/{id}` | 更新 `mastered` 状态 |
| GET | `/api/agents/catalog` | 智能体目录与可运行链路 |
| POST | `/api/agents/runs` | 发起评审（202），`kind ∈ resume_audit / job_match / full_review` |
| GET | `/api/agents/runs?limit=` | 评审列表 |
| GET | `/api/agents/runs/{id}` | 评审详情（含步骤与输出） |
| GET | `/api/agents/runs/{id}/events` | SSE 事件流：`snapshot` / `step.updated` / `run.updated` / `run.finished` |

交互式文档：后端启动后访问 <http://127.0.0.1:8000/docs>。

## 测试

```bash
cd backend
PYTHONPATH=. python -m pytest -q      # 10 passed
```

- `tests/test_engine.py`：解析器、ATS 评分、JD 拆解、匹配与面试题生成等纯函数测试。
- `tests/test_api.py`：简历/岗位/投递 CRUD、校验分支、评审流水线、SSE 与导出输出的接口测试（使用独立的 `tests/test_offerpilot.db`）。

## 工程结构

```
offerpilot/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI 入口，挂载 /api 与前端构建产物（SPA fallback）
│   │   ├── config.py            # pydantic-settings，OFFERPILOT_* 环境变量
│   │   ├── database.py          # async engine + session（SQLite 使用 NullPool）
│   │   ├── models.py            # Resume / Job / Application / InterviewQuestion / AgentRun / AgentStep
│   │   ├── schemas.py           # Pydantic v2 请求/响应模型
│   │   ├── serializers.py       # ORM → dict（解析结果、匹配结果等 JSON 字段）
│   │   ├── seed.py              # 虚构示例数据 + 演示流水线
│   │   ├── agents/
│   │   │   ├── base.py          # BaseAgent 抽象与统一输出结构
│   │   │   ├── specialists.py   # 五位智能体的具体实现
│   │   │   ├── orchestrator.py  # 链路编排、步进入库、事件发布
│   │   │   └── broker.py        # 进程内 pub/sub，SSE 订阅
│   │   ├── services/
│   │   │   ├── text.py          # 确定性推理引擎：解析、评分、匹配、改写、出题、计划
│   │   │   └── llm.py           # OpenAI 兼容 Chat Completions 客户端（可选）
│   │   └── routers/             # resumes / jobs / applications / questions / agents / dashboard
│   ├── tests/
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── pages/Landing.tsx            # 产品落地页
│   │   ├── pages/Workspace.tsx          # 工作台壳层（侧边栏、示例数据、toast）
│   │   ├── pages/workspace/*.tsx        # 总览/简历/岗位/投递/面试/轨迹
│   │   ├── components/                  # Icons、Ring/Bar/Radar、Modal、StepDetail、Reveal…
│   │   ├── lib/                         # 类型、fetch 封装、SSE 订阅、hooks、格式化
│   │   └── styles/global.css            # 设计系统（颜色、字阶、材质、动效与降级）
│   └── vite.config.ts                   # 开发代理 /api → 127.0.0.1:8000
└── docs/                                # 截图索引与申请材料
```

## 前端设计说明

界面遵循 Apple 官网式的设计语言，参考了社区公开的 `apple-design` 与 `frontend-design` 技能文档：

- **克制的色板**：白 / `#f5f5f7` 浅灰 / `#1d1d1f` 墨色为底，仅用蓝 `#0071e3`、绿 `#30d158`、橙 `#ff9f0a`、红 `#ff453a`、紫 `#bf5af2` 表达状态与数据。
- **排版**：系统字体栈（含中文 Noto Sans SC 回退），大标题使用 `clamp()` 流式字号与 `-0.04em` 级紧字距，正文行高 1.5–1.6。
- **材质与层级**：导航与侧边栏使用 `backdrop-filter` 毛玻璃；卡片以极轻的阴影与描边分层，而不是重边框。
- **流体交互**：所有按钮按压即 `scale(0.97)`、100ms `ease-out`；卡片、弹窗、时间线使用 `cubic-bezier(0.22, 1, 0.36, 1)` 的出场曲线；环形进度与柱状条带过渡动画；首页滚动驱动工作流进度线与 hero 视差。
- **可访问性**：支持 `prefers-reduced-motion`（关闭动效与视差）、`prefers-reduced-transparency`（退化为不透明背景）与键盘焦点环。
- **响应式**：≤1080px 名册与详情页改为纵向/横向滑动布局，≤900px 侧边栏变为顶部横排导航。

## 已知边界与路线

- 当前为单用户本地应用，没有账号体系与权限隔离；如需多用户，可在 `models.py` 增加 `User` 并给各表加外键。
- SQLite 足够个人使用；`OFFERPILOT_DATABASE_URL` 可切换到 PostgreSQL（需安装对应 async 驱动）。
- LLM 模式目前只用于润色定制文案，评分与匹配始终由确定性引擎完成，保证结果可复现；后续可让 LLM 参与 JD 拆解并提供置信度回退。
- 面试教练暂不包含语音作答与评分；可扩展为录音转写 + 要点覆盖分析。
- 进程内 broker 仅适用于单 worker 部署；多实例需替换为 Redis Pub/Sub。

## License

[MIT](LICENSE)