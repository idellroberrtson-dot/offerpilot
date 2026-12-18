import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { Icon } from "../components/Icons";
import { Reveal } from "../components/Reveal";
import { Bar, Ring } from "../components/Ring";

const GITHUB_URL = "https://github.com/idellroberrtson-dot/offerpilot";

const AGENTS = [
  {
    key: "resume_analyst",
    name: "简历诊断师",
    role: "Resume Analyst",
    icon: "doc",
    headline: "先看清简历的问题，再谈优化。",
    body: "解析简历结构，从基本信息、量化成果、行动动词到关键词密度共 8 个维度打分，每个扣分项都给出具体改法。",
    points: ["8 维可解释评分", "问题按优先级排序", "识别 70+ 技术关键词"],
  },
  {
    key: "job_matcher",
    name: "岗位匹配官",
    role: "Job Matcher",
    icon: "target",
    headline: "把 JD 拆开，和你的简历逐项对照。",
    body: "自动区分 JD 里的必备技能与加分技能，结合方向相关度计算匹配分，并告诉你每一处差距该怎么补。",
    points: ["必备 / 加分技能拆解", "4 维匹配模型", "差距清单附补齐建议"],
  },
  {
    key: "resume_tailor",
    name: "简历定制师",
    role: "Resume Tailor",
    icon: "wand",
    headline: "针对这一个岗位，重写这一份简历。",
    body: "按目标 JD 重写职业概述、替换弱动词、补全量化结构并规划关键词布局，每一处修改都标明理由。",
    points: ["职业概述重写", "经历要点逐条改写", "关键词落位建议"],
  },
  {
    key: "interview_coach",
    name: "面试教练",
    role: "Interview Coach",
    icon: "mic",
    headline: "从你的简历里，长出面试题。",
    body: "结合项目经历、JD 技能要求与行为面试模型，生成分类型题库，附答题框架与可以引用的简历证据。",
    points: ["项目深挖题", "高频技术题", "STAR 答题框架"],
  },
  {
    key: "action_planner",
    name: "求职策略师",
    role: "Action Planner",
    icon: "compass",
    headline: "把结论收束成一张 7 天行动表。",
    body: "汇总前序智能体的输出，计算综合就绪度，按影响和时间排出优先级，明确接下来 7 天每天该做什么。",
    points: ["综合就绪度", "按影响排序的待办", "7 天行动计划"],
  },
];

const WORKFLOW_STEPS = [
  { icon: "upload", title: "上传简历", desc: "支持 .pdf、.docx、.txt 与直接粘贴，自动抽取技能、经历与联系方式。", time: "即时" },
  { icon: "pin", title: "添加目标岗位", desc: "粘贴 JD，自动区分必备与加分技能，识别岗位方向与招聘类型。", time: "约 10 秒" },
  { icon: "bolt", title: "一键全流程评审", desc: "五位智能体依次接力、共享上下文，SSE 把执行轨迹实时推送到界面。", time: "约 2 秒" },
  { icon: "wand", title: "按建议打磨简历", desc: "概述、要点改写、关键词落位逐条给出理由，缺失的真实数据用占位符提醒你补。", time: "约 30 分钟" },
  { icon: "kanban", title: "面试与投递跟进", desc: "针对岗位生成面试题库，把每一次投递放进看板，下一次动作不再遗漏。", time: "持续" },
];

const CAPABILITIES = [
  { icon: "chart", title: "可解释的评分", desc: "不是黑盒打分。每个维度都有得分、依据与具体改法，AI 不替你编造经历。", span: "wide" },
  { icon: "layers", title: "实时 Agent 轨迹", desc: "每一步的状态、耗时与输出通过 SSE 实时推送，失败也能定位到具体智能体。", span: "wide" },
  { icon: "wand", title: "定制改写，不改事实", desc: "弱动词替换、量化结构补全；缺失的数字用占位符提醒你自己填。", span: "" },
  { icon: "kanban", title: "投递看板", desc: "六个阶段拖拽流转，下一次动作与到期提醒集中呈现。", span: "" },
  { icon: "mic", title: "按岗生成的面试题", desc: "项目深挖、技术基础、行为面试与反问环节，附答题框架与证据。", span: "" },
  { icon: "shield", title: "本地引擎，也能接大模型", desc: "零配置即可运行；配置任意 OpenAI 兼容 Key 后，改写文案自动升级。", span: "" },
];

function AgentPreview({ agentKey }: { agentKey: string }) {
  if (agentKey === "resume_analyst") {
    return (
      <div className="ap">
        <div className="ap-top">
          <Ring value={93} size={116} tone="excellent" label="ATS 得分" />
          <div className="ap-top-info">
            <span className="pill pill-green">优秀 · A</span>
            <p>8 个维度评分 93/100，发现 1 个可改进项，高优先级 0 个。</p>
          </div>
        </div>
        <div className="ap-dim-list">
          {[
            { label: "量化成果", value: 20, max: 20 },
            { label: "技能清晰度", value: 10, max: 10 },
            { label: "行动动词", value: 11.8, max: 15 },
            { label: "经历深度", value: 11.2, max: 15 },
          ].map((d, i) => (
            <div className="ap-dim" key={d.label}>
              <div className="ap-dim-head">
                <span>{d.label}</span>
                <strong>
                  {d.value}
                  <small>/{d.max}</small>
                </strong>
              </div>
              <Bar value={d.value} max={d.max} tone={d.value / d.max >= 0.8 ? "green" : "blue"} delay={i * 80} />
            </div>
          ))}
        </div>
        <div className="ap-note">
          <Icon name="alert" size={15} /> 行动动词偏弱：3 条要点以「负责 / 使用」开头，已给出改写示例。
        </div>
      </div>
    );
  }
  if (agentKey === "job_matcher") {
    const matched = ["Python", "FastAPI", "Agent", "RAG", "LangGraph", "MySQL", "Redis", "Docker", "Linux"];
    const missing = ["大模型", "向量检索", "索引优化", "并发编程"];
    return (
      <div className="ap">
        <div className="ap-top">
          <Ring value={76} size={116} tone="good" label="匹配得分" />
          <div className="ap-top-info">
            <span className="pill pill-blue">较为匹配</span>
            <p>21 项必备技能命中 17 项，覆盖率 81%；另有 2 项加分技能待补。</p>
          </div>
        </div>
        <div className="ap-chips-block">
          <span className="ap-caption">已命中</span>
          <div className="chips">
            {matched.map((s) => (
              <span className="chip chip-matched" key={s}>
                <Icon name="check" size={12} /> {s}
              </span>
            ))}
          </div>
          <span className="ap-caption">JD 要求但简历未出现</span>
          <div className="chips">
            {missing.map((s) => (
              <span className="chip chip-gap" key={s}>
                {s}
              </span>
            ))}
          </div>
        </div>
      </div>
    );
  }
  if (agentKey === "resume_tailor") {
    return (
      <div className="ap">
        <div className="ap-block">
          <span className="ap-caption">职业概述 · 重写建议</span>
          <p className="ap-quote">
            求职意向：AI Agent 后端开发工程师。西安工程大学计算机科学与技术本科。熟悉 Python、FastAPI、Agent、RAG；主导知识库检索链路重构，Top-5 召回命中率从 62% 提升至 84%。
          </p>
        </div>
        <div className="ap-block">
          <span className="ap-caption">经历要点 · 改写示例</span>
          <p className="ap-before">负责前端页面开发，使用 React + TypeScript 实现简历解析、投递看板拖拽与面试题库管理</p>
          <p className="ap-after">
            使用 React + TypeScript 实现 Apple 风格前端，通过组件懒加载与首屏优化，使首屏耗时 / 包体积改善
            <em> &lt;填入真实比例&gt;%</em>。
          </p>
        </div>
        <div className="chips">
          {["向量检索", "大模型", "索引优化", "Kubernetes", "MCP"].map((k) => (
            <span className="chip chip-key" key={k}>
              + {k}
            </span>
          ))}
        </div>
      </div>
    );
  }
  if (agentKey === "interview_coach") {
    return (
      <div className="ap">
        <div className="ap-q">
          <div className="ap-q-head">
            <span className="pill pill-violet">项目深挖</span>
            <span className="ap-caption">进阶</span>
          </div>
          <p>你在简历中写到「主导内部知识库问答服务的检索链路重构」。当时的背景和目标是什么？你做了哪些关键决策？</p>
          <div className="ap-hint">
            <Icon name="spark" size={14} /> STAR 结构：背景 → 目标 → 你的动作与取舍 → 用数据说明结果与复盘。
          </div>
        </div>
        <div className="ap-q">
          <div className="ap-q-head">
            <span className="pill pill-blue">技术基础</span>
            <span className="ap-caption">进阶</span>
          </div>
          <p>RAG 的完整链路是什么？召回效果差你会如何优化？</p>
          <div className="ap-hint">
            <Icon name="spark" size={14} /> 切分、Embedding、向量检索 + BM25、Rerank、上下文压缩与评测集。
          </div>
        </div>
        <div className="ap-footer-line">共 14 道题 · 项目深挖 3 · 技术基础 9 · 行为面试 2</div>
      </div>
    );
  }
  return (
    <div className="ap">
      <div className="ap-top">
        <Ring value={86} size={116} tone="violet" label="就绪度" />
        <div className="ap-top-info">
          <span className="pill pill-green">可以投递</span>
          <p>ATS 93 · 匹配 76 · 题库 14 题，综合就绪度 86%。</p>
        </div>
      </div>
      <div className="ap-priorities">
        {[
          ["高", "补充关键词「向量检索 / 大模型」"],
          ["高", "改写弱动词开头的经历要点"],
          ["中", "完成一轮 45 分钟模拟面试"],
        ].map(([impact, text]) => (
          <div className="ap-priority" key={text}>
            <span className={`impact impact-${impact === "高" ? "high" : "mid"}`}>{impact}</span>
            <span>{text}</span>
          </div>
        ))}
      </div>
      <div className="ap-week">
        {["结构", "量化", "短板", "技术面", "模拟", "投递", "复盘"].map((d, i) => (
          <div className="ap-day" key={d}>
            <span>D{i + 1}</span>
            <strong>{d}</strong>
          </div>
        ))}
      </div>
    </div>
  );
}

function useScrollProgress(ref: React.RefObject<HTMLElement>) {
  const [progress, setProgress] = useState(0);
  useEffect(() => {
    const onScroll = () => {
      const el = ref.current;
      if (!el) return;
      const rect = el.getBoundingClientRect();
      const vh = window.innerHeight;
      const total = rect.height - vh * 0.5;
      const passed = vh * 0.75 - rect.top;
      setProgress(Math.max(0, Math.min(1, passed / Math.max(1, total))));
    };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);
    return () => {
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
    };
  }, [ref]);
  return progress;
}

export function Landing() {
  const [active, setActive] = useState(0);
  const [manual, setManual] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const [heroShift, setHeroShift] = useState(0);
  const workflowRef = useRef<HTMLElement>(null);
  const progress = useScrollProgress(workflowRef);

  useEffect(() => {
    const onScroll = () => {
      setScrolled(window.scrollY > 24);
      const h = Math.min(1, window.scrollY / 900);
      setHeroShift(h);
    };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    if (manual) return;
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduce) return;
    const timer = window.setInterval(() => setActive((i) => (i + 1) % AGENTS.length), 6500);
    return () => window.clearInterval(timer);
  }, [manual]);

  const agent = AGENTS[active];

  return (
    <div className="landing">
      <header className={`nav ${scrolled ? "nav-scrolled" : ""}`}>
        <div className="nav-inner">
          <Link to="/" className="nav-brand" aria-label="OfferPilot 首页">
            <span className="brand-mark">
              <Icon name="spark" size={15} />
            </span>
            OfferPilot
          </Link>
          <nav className="nav-links" aria-label="页面导航">
            <a href="#agents">智能体</a>
            <a href="#workflow">工作流</a>
            <a href="#metrics">依据</a>
            <a href="#features">能力</a>
          </nav>
          <Link to="/app" className="btn btn-primary btn-sm nav-cta">
            打开工作台
          </Link>
        </div>
      </header>

      <section className="hero">
        <div className="hero-glow hero-glow-a" aria-hidden />
        <div className="hero-glow hero-glow-b" aria-hidden />
        <div className="hero-inner">
          <h1 className="hero-title">
            让每一次投递，
            <br />
            <span className="hero-title-soft">都有备而来。</span>
          </h1>
          <p className="hero-sub">
            五位 AI 智能体协同工作，把简历诊断、岗位匹配、定制改写、面试演练和投递追踪，收进一个安静而强大的工作台。
          </p>
          <div className="hero-cta">
            <Link to="/app" className="btn btn-primary btn-lg">
              打开工作台 <Icon name="arrowRight" size={17} />
            </Link>
            <a href="#agents" className="hero-link">
              认识智能体 <Icon name="arrowDown" size={15} />
            </a>
          </div>
          <p className="hero-fine">本地推理引擎开箱即用 · 可选接入任意 OpenAI 兼容模型</p>
        </div>

        <div className="hero-stage" style={{ transform: `translate3d(0, ${heroShift * -26}px, 0) scale(${1 - heroShift * 0.03})` }}>
          <div className="hero-window">
            <div className="hw-bar">
              <span className="hw-dots" aria-hidden>
                <i />
                <i />
                <i />
              </span>
              <span className="hw-title">OfferPilot — 全流程评审</span>
              <span className="hw-status">
                <i /> 已完成 · 1.2 秒
              </span>
            </div>
            <div className="hw-body">
              <aside className="hw-side">
                <div className="hw-side-label">智能体接力</div>
                {[
                  ["简历诊断师", "93 分", "doc"],
                  ["岗位匹配官", "76 分", "target"],
                  ["简历定制师", "6 条建议", "wand"],
                  ["面试教练", "14 道题", "mic"],
                  ["求职策略师", "86%", "compass"],
                ].map(([name, meta, icon], i) => (
                  <div className="hw-step" key={name} style={{ animationDelay: `${300 + i * 160}ms` }}>
                    <span className="hw-step-icon">
                      <Icon name={icon} size={14} />
                    </span>
                    <div>
                      <strong>{name}</strong>
                      <span>{meta}</span>
                    </div>
                    <span className="hw-check">
                      <Icon name="check" size={11} strokeWidth={2.4} />
                    </span>
                  </div>
                ))}
              </aside>
              <div className="hw-main">
                <div className="hw-main-head">
                  <div>
                    <span className="hw-caption">全流程评审</span>
                    <h3>林知远 · AI Agent 后端 × 星云智能</h3>
                  </div>
                  <span className="pill pill-green">建议投递</span>
                </div>
                <div className="hw-gauges">
                  <div className="hw-gauge">
                    <Ring value={93} size={92} stroke={8} tone="excellent" />
                    <span>ATS 诊断</span>
                  </div>
                  <div className="hw-gauge">
                    <Ring value={76} size={92} stroke={8} tone="good" />
                    <span>岗位匹配</span>
                  </div>
                  <div className="hw-gauge">
                    <Ring value={86} size={92} stroke={8} tone="violet" />
                    <span>综合就绪度</span>
                  </div>
                </div>
                <div className="hw-list">
                  <div className="hw-list-row">
                    <Icon name="check" size={14} />
                    <span>补齐关键词「向量检索 / 大模型 / 索引优化」</span>
                    <em>高</em>
                  </div>
                  <div className="hw-list-row">
                    <Icon name="check" size={14} />
                    <span>改写 3 条弱动词经历要点并补齐量化结果</span>
                    <em>中</em>
                  </div>
                  <div className="hw-list-row">
                    <Icon name="check" size={14} />
                    <span>从 14 道面试题中挑 5 道做一轮模拟面试</span>
                    <em>中</em>
                  </div>
                </div>
              </div>
            </div>
          </div>
          <div className="hero-chip hero-chip-a">
            <span className="dot dot-green" /> 匹配官命中 17 / 21 项必备技能
          </div>
          <div className="hero-chip hero-chip-b">
            <Icon name="mic" size={14} /> 面试教练已生成 14 道题
          </div>
        </div>
      </section>

      <section className="section section-light" id="agents">
        <div className="container">
          <Reveal className="section-head">
            <h2 className="display">
              五位智能体，<br className="br-mobile" />
              各司其职。
            </h2>
            <p className="lede">
              它们不是五个聊天窗口。每完成一步，结论与证据都会写进共享上下文，交给下一位继续推理。
            </p>
          </Reveal>

          <div className="roster">
            <div className="roster-tabs" role="tablist" aria-label="智能体列表">
              {AGENTS.map((a, i) => (
                <button
                  key={a.key}
                  role="tab"
                  aria-selected={i === active}
                  className={`roster-tab ${i === active ? "is-active" : ""}`}
                  onClick={() => {
                    setActive(i);
                    setManual(true);
                  }}
                >
                  <span className="roster-icon">
                    <Icon name={a.icon} size={20} />
                  </span>
                  <span className="roster-text">
                    <strong>{a.name}</strong>
                    <small>{a.role}</small>
                  </span>
                  <Icon name="chevronRight" size={16} className="roster-arrow" />
                </button>
              ))}
            </div>

            <div className="roster-panel">
              <div className="roster-panel-head" key={agent.key}>
                <h3>{agent.headline}</h3>
                <p>{agent.body}</p>
                <ul className="roster-points">
                  {agent.points.map((p) => (
                    <li key={p}>
                      <Icon name="check" size={14} /> {p}
                    </li>
                  ))}
                </ul>
              </div>
              <div className="roster-demo" key={`${agent.key}-demo`}>
                <div className="roster-demo-bar">
                  <span className="dot dot-blue" /> {agent.name} · 输出示例
                </div>
                <AgentPreview agentKey={agent.key} />
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="section section-alt" id="workflow" ref={workflowRef}>
        <div className="container">
          <Reveal className="section-head">
            <h2 className="display">
              从一份简历，
              <br className="br-mobile" />
              到一份 Offer。
            </h2>
            <p className="lede">五个步骤，一条完整的求职链路。你只需要准备简历和想投的岗位。</p>
          </Reveal>

          <div className="flow">
            <div className="flow-line" aria-hidden>
              <div className="flow-line-fill" style={{ transform: `scaleX(${Math.max(0.04, progress)})` }} />
            </div>
            {WORKFLOW_STEPS.map((step, i) => (
              <Reveal key={step.title} className="flow-step" delay={i * 70}>
                <div className="flow-node">
                  <Icon name={step.icon} size={22} />
                </div>
                <div className="flow-card">
                  <span className="flow-index">0{i + 1}</span>
                  <h3>{step.title}</h3>
                  <p>{step.desc}</p>
                  <span className="flow-time">
                    <Icon name="clock" size={13} /> {step.time}
                  </span>
                </div>
              </Reveal>
            ))}
          </div>
        </div>
      </section>

      <section className="section section-dark" id="metrics">
        <div className="container">
          <Reveal className="section-head">
            <h2 className="display display-dark">
              每个结论，
              <br className="br-mobile" />
              都有依据。
            </h2>
            <p className="lede lede-dark">不靠感觉，不编经历。数字来自可复现的评分模型与真实的执行轨迹。</p>
          </Reveal>
          <div className="metrics">
            {[
              { num: "8", unit: "个维度", title: "简历诊断", desc: "基本信息、量化成果、行动动词、关键词密度等 8 项可解释指标。" },
              { num: "5", unit: "个智能体", title: "协同接力", desc: "共享上下文依次推理，每一步的状态、耗时与输出都可回放。" },
              { num: "4", unit: "个维度", title: "岗位匹配", desc: "必备技能、加分项、关键词覆盖与方向相关度加权计算。" },
              { num: "7", unit: "天计划", title: "行动排期", desc: "按影响与耗时排出优先级，每天做什么一目了然。" },
            ].map((m, i) => (
              <Reveal key={m.title} className="metric" delay={i * 80}>
                <div className="metric-num">
                  {m.num}
                  <span>{m.unit}</span>
                </div>
                <h3>{m.title}</h3>
                <p>{m.desc}</p>
              </Reveal>
            ))}
          </div>
        </div>
      </section>

      <section className="section section-light" id="features">
        <div className="container">
          <Reveal className="section-head">
            <h2 className="display">
              不止是聊天框。
              <br className="br-mobile" />
              <span className="display-soft">是一套完整的工作流。</span>
            </h2>
            <p className="lede">从判断到行动，每一环都有对应的界面、数据与可验证的结果。</p>
          </Reveal>
          <div className="bento">
            {CAPABILITIES.map((c, i) => (
              <Reveal key={c.title} className={`bento-card ${c.span === "wide" ? "bento-wide" : ""}`} delay={i * 60}>
                <span className="bento-icon">
                  <Icon name={c.icon} size={20} />
                </span>
                <h3>{c.title}</h3>
                <p>{c.desc}</p>
              </Reveal>
            ))}
          </div>
        </div>
      </section>

      <section className="cta">
        <div className="container cta-inner">
          <Reveal>
            <h2 className="display">
              下一次投递，
              <br className="br-mobile" />
              准备好了吗？
            </h2>
            <div className="cta-actions">
              <Link to="/app" className="btn btn-primary btn-lg">
                打开工作台 <Icon name="arrowRight" size={17} />
              </Link>
              <a className="link-arrow" href={GITHUB_URL} target="_blank" rel="noreferrer">
                查看源码 <Icon name="arrowUpRight" size={15} />
              </a>
            </div>
          </Reveal>
        </div>
      </section>

      <footer className="footer">
        <div className="container footer-inner">
          <div className="footer-brand">
            <span className="brand-mark">
              <Icon name="spark" size={15} />
            </span>
            OfferPilot
          </div>
          <div className="footer-links">
            <Link to="/app">工作台</Link>
            <a href="#agents">智能体</a>
            <a href="#workflow">工作流</a>
            <a href={GITHUB_URL} target="_blank" rel="noreferrer">
              GitHub
            </a>
          </div>
          <p className="footer-note">© 2026 OfferPilot · 演示数据中的人物与公司均为虚构</p>
        </div>
      </footer>
    </div>
  );
}