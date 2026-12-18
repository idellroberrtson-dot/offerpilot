import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { Icon } from "../../components/Icons";
import { NewRunModal } from "../../components/NewRunModal";
import { Ring } from "../../components/Ring";
import { StepDetailView } from "../../components/StepDetail";
import { api, openRunStream } from "../../lib/api";
import { formatDateTime, formatDuration, KIND_LABEL, relativeTime, STATUS_LABEL } from "../../lib/format";
import { useAsync } from "../../lib/hooks";
import type { AgentRun, AgentStep } from "../../lib/types";

const AGENT_ICON: Record<string, string> = {
  resume_analyst: "doc",
  job_matcher: "target",
  resume_tailor: "wand",
  interview_coach: "mic",
  action_planner: "compass",
};

const TERMINAL = ["completed", "failed"];

export function Runs() {
  const { runId } = useParams();
  if (runId) return <RunDetail runId={Number(runId)} />;
  return <RunsList />;
}

function RunsList() {
  const navigate = useNavigate();
  const { data, loading, error, reload } = useAsync(() => api.runs(50), []);
  const [showNew, setShowNew] = useState(false);
  const runs = data ?? [];

  return (
    <div className="page">
      <header className="page-head">
        <div>
          <h1>智能体轨迹</h1>
          <p>每一次评审的执行过程、耗时与完整输出都可以回放</p>
        </div>
        <div className="page-actions">
          <button className="btn btn-secondary btn-sm" onClick={reload} aria-label="刷新">
            <Icon name="refresh" size={16} />
          </button>
          <button className="btn btn-primary btn-sm" onClick={() => setShowNew(true)}>
            <Icon name="play" size={14} /> 新建评审
          </button>
        </div>
      </header>

      {error && (
        <div className="form-error">
          <Icon name="alert" size={15} /> {error}
        </div>
      )}
      {loading && !data && <div className="skeleton skeleton-card" />}

      {data && runs.length === 0 && (
        <div className="welcome-card">
          <span className="welcome-icon">
            <Icon name="layers" size={26} />
          </span>
          <h2>还没有评审记录</h2>
          <p>选择一份简历和一个岗位，五位智能体会依次接力，执行轨迹会实时出现在这里。</p>
          <div className="welcome-actions">
            <button className="btn btn-primary" onClick={() => setShowNew(true)}>
              新建评审
            </button>
          </div>
        </div>
      )}

      {data && runs.length > 0 && (
        <div className="runs-table card">
          {runs.map((run) => {
            const s = run.output?.summary || {};
            return (
              <button key={run.id} className="runs-row" onClick={() => navigate(`/app/runs/${run.id}`)}>
                <span className={`run-dot run-status-${run.status}`}>
                  {run.status === "completed" ? <Icon name="check" size={14} /> : run.status === "failed" ? <Icon name="close" size={14} /> : <Icon name="refresh" size={14} />}
                </span>
                <div className="runs-row-main">
                  <strong>{run.title}</strong>
                  <small>
                    {KIND_LABEL[run.kind] || run.kind} · {relativeTime(run.created_at)} · {STATUS_LABEL[run.status] || run.status}
                    {run.status === "completed" ? ` · 耗时 ${formatDuration(run.duration_ms)}` : ""} ·{" "}
                    {run.engine === "llm" ? "大模型引擎" : "本地引擎"}
                  </small>
                </div>
                <div className="runs-row-scores">
                  {typeof s.ats_score === "number" && <span className="mini-score">ATS {s.ats_score}</span>}
                  {typeof s.match_score === "number" && <span className="mini-score">匹配 {s.match_score}</span>}
                  {typeof s.readiness_score === "number" && <span className="mini-score mini-score-strong">就绪 {s.readiness_score}%</span>}
                </div>
                <Icon name="chevronRight" size={16} className="run-row-arrow" />
              </button>
            );
          })}
        </div>
      )}

      {showNew && <NewRunModal open={showNew} onClose={() => setShowNew(false)} />}
    </div>
  );
}

function RunDetail({ runId }: { runId: number }) {
  const [run, setRun] = useState<AgentRun | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [expanded, setExpanded] = useState<Record<number, boolean>>({});
  const [showNew, setShowNew] = useState(false);
  const runRef = useRef<AgentRun | null>(null);
  runRef.current = run;

  useEffect(() => {
    let alive = true;
    let closeStream: (() => void) | null = null;
    setRun(null);
    setError(null);

    api
      .run(runId)
      .then((initial) => {
        if (!alive) return;
        setRun(initial);
        if (!TERMINAL.includes(initial.status)) {
          closeStream = openRunStream(runId, (event) => {
            if (!alive) return;
            if (event.type === "snapshot" || event.type === "run.updated" || event.type === "run.finished") {
              setRun(event.run);
            } else if (event.type === "step.updated") {
              setRun((prev) => {
                if (!prev) return prev;
                const steps = (prev.steps || []).map((s) => (s.id === event.step.id ? event.step : s));
                return { ...prev, steps };
              });
            }
          });
        }
      })
      .catch((e) => alive && setError(e.message || "加载失败"));

    // Polling fallback (also covers SSE reconnects on flaky networks).
    const timer = window.setInterval(async () => {
      const cur = runRef.current;
      if (cur && TERMINAL.includes(cur.status)) return;
      try {
        const fresh = await api.run(runId);
        if (alive) setRun(fresh);
      } catch {
        /* ignore */
      }
    }, 1500);

    return () => {
      alive = false;
      window.clearInterval(timer);
      if (closeStream) closeStream();
    };
  }, [runId]);

  if (error) {
    return (
      <div className="page">
        <div className="empty-card">
          <Icon name="alert" size={24} />
          <h2>加载失败</h2>
          <p>{error}</p>
          <Link className="btn btn-primary" to="/app/runs">
            返回轨迹列表
          </Link>
        </div>
      </div>
    );
  }

  if (!run) {
    return (
      <div className="page">
        <div className="skeleton skeleton-title" />
        <div className="skeleton skeleton-card" />
      </div>
    );
  }

  const steps = run.steps ?? [];
  const summary = run.output?.summary || {};
  const done = run.status === "completed";
  const isExpanded = (step: AgentStep) => expanded[step.id] ?? true;

  return (
    <div className="page">
      <header className="page-head">
        <div>
          <Link to="/app/runs" className="back-link">
            <Icon name="chevronRight" size={14} /> 全部轨迹
          </Link>
          <h1 className="run-title">{run.title}</h1>
          <p>
            {KIND_LABEL[run.kind] || run.kind} · 发起于 {formatDateTime(run.created_at)} · {run.engine === "llm" ? `大模型引擎（${run.total_tokens} tokens）` : "本地推理引擎"}
            {done ? ` · 总耗时 ${formatDuration(run.duration_ms)}` : ""}
          </p>
        </div>
        <div className="page-actions">
          <span className={`status-pill status-${run.status}`}>
            {run.status === "running" && <i className="pulse-dot" />}
            {STATUS_LABEL[run.status] || run.status}
          </span>
          <button className="btn btn-secondary btn-sm" onClick={() => setShowNew(true)}>
            <Icon name="plus" size={15} /> 新建评审
          </button>
        </div>
      </header>

      {run.status === "failed" && (
        <div className="form-error">
          <Icon name="alert" size={15} /> 评审失败：{run.error || "未知错误"}
        </div>
      )}

      {done && (
        <div className="run-summary card">
          {typeof summary.ats_score === "number" && (
            <div className="run-summary-item">
              <Ring value={summary.ats_score} size={84} stroke={8} tone={summary.ats_score >= 85 ? "excellent" : summary.ats_score >= 70 ? "good" : "stretch"} />
              <span>ATS 诊断</span>
            </div>
          )}
          {typeof summary.match_score === "number" && (
            <div className="run-summary-item">
              <Ring value={summary.match_score} size={84} stroke={8} tone={summary.match_score >= 80 ? "excellent" : summary.match_score >= 65 ? "good" : summary.match_score >= 45 ? "stretch" : "low"} />
              <span>岗位匹配</span>
            </div>
          )}
          {typeof summary.readiness_score === "number" && (
            <div className="run-summary-item">
              <Ring value={summary.readiness_score} size={84} stroke={8} tone="violet" />
              <span>综合就绪度</span>
            </div>
          )}
          {summary.verdict && (
            <div className="run-summary-verdict">
              <span className="pill pill-green">结论</span>
              <p>{summary.verdict}</p>
            </div>
          )}
        </div>
      )}

      <div className="timeline">
        {steps.map((step, i) => (
          <div className={`tl-step tl-${step.status}`} key={step.id}>
            <div className="tl-rail">
              <div className="tl-node">
                {step.status === "completed" ? (
                  <Icon name="check" size={15} strokeWidth={2.4} />
                ) : step.status === "failed" ? (
                  <Icon name="close" size={15} strokeWidth={2.4} />
                ) : (
                  <span>{i + 1}</span>
                )}
              </div>
              {i < steps.length - 1 && <div className="tl-line" />}
            </div>
            <div className="tl-body card">
              <div className="tl-head">
                <span className="tl-agent-icon">
                  <Icon name={AGENT_ICON[step.agent_key] || "spark"} size={18} />
                </span>
                <div className="tl-head-main">
                  <div className="tl-agent-line">
                    <strong>{step.agent_name}</strong>
                    <span className={`status-pill status-${step.status}`}>{STATUS_LABEL[step.status] || step.status}</span>
                    {step.duration_ms > 0 && <span className="tl-meta">{formatDuration(step.duration_ms)}</span>}
                    {step.tokens > 0 && <span className="tl-meta">{step.tokens} tokens</span>}
                  </div>
                  <h3>{step.title}</h3>
                  {step.summary && <p className="tl-summary">{step.summary}</p>}
                </div>
                {step.status === "completed" && step.detail && Object.keys(step.detail).length > 0 && (
                  <button className="icon-btn tl-toggle" onClick={() => setExpanded((e) => ({ ...e, [step.id]: !isExpanded(step) }))} aria-label="展开或收起输出">
                    <Icon name={isExpanded(step) ? "chevronDown" : "chevronRight"} size={17} />
                  </button>
                )}
              </div>
              {step.status === "running" && (
                <div className="tl-progress">
                  <span className="shimmer" /> 正在分析…
                </div>
              )}
              {step.status === "pending" && <div className="tl-pending">等待上一位智能体完成…</div>}
              {step.status === "completed" && step.detail && Object.keys(step.detail).length > 0 && isExpanded(step) && (
                <div className="tl-detail">
                  <StepDetailView step={step} />
                </div>
              )}
            </div>
          </div>
        ))}
        {steps.length === 0 && run.status === "queued" && <div className="card tl-pending">正在排队准备执行…</div>}
      </div>

      {showNew && <NewRunModal open={showNew} onClose={() => setShowNew(false)} />}
    </div>
  );
}