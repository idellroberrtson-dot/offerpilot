import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Icon } from "../../components/Icons";
import { NewRunModal } from "../../components/NewRunModal";
import { Radar, Ring } from "../../components/Ring";
import { api } from "../../lib/api";
import { daysLabel, formatDateTime, formatDuration, KIND_LABEL, relativeTime, stageLabel, STATUS_LABEL } from "../../lib/format";
import { useAsync, useFlash } from "../../lib/hooks";

export function Dashboard() {
  const navigate = useNavigate();
  const { data, loading, error, reload } = useAsync(api.dashboard, []);
  const [showRun, setShowRun] = useState(false);
  const [flash, setFlash] = useFlash();
  const [loadingDemo, setLoadingDemo] = useState(false);

  const loadDemo = async () => {
    setLoadingDemo(true);
    try {
      const res = await api.loadDemo();
      setFlash(res.message);
      await reload();
    } catch (e: any) {
      setFlash(e.message || "载入失败");
    } finally {
      setLoadingDemo(false);
    }
  };

  if (loading && !data) {
    return (
      <div className="page">
        <div className="skeleton skeleton-title" />
        <div className="stat-grid">
          {[0, 1, 2, 3].map((i) => (
            <div className="skeleton skeleton-card" key={i} />
          ))}
        </div>
      </div>
    );
  }

  if (error && !data) {
    return (
      <div className="page">
        <div className="empty-card">
          <Icon name="alert" size={26} />
          <h2>加载失败</h2>
          <p>{error}</p>
          <button className="btn btn-primary" onClick={reload}>
            重试
          </button>
        </div>
      </div>
    );
  }

  if (!data) return null;

  const isEmpty = data.stats.resume_count === 0 && data.stats.job_count === 0;
  if (isEmpty) {
    return (
      <div className="page">
        <header className="page-head">
          <div>
            <h1>总览</h1>
            <p>你的求职进度与智能体动态</p>
          </div>
        </header>
        <div className="welcome-card">
          <span className="welcome-icon">
            <Icon name="spark" size={26} />
          </span>
          <h2>欢迎来到 OfferPilot</h2>
          <p>还没有数据。你可以一键载入一份完整的示例数据集（2 份简历、5 个岗位、5 条投递记录与 6 次真实智能体评审），或者从添加自己的简历开始。</p>
          <div className="welcome-actions">
            <button className="btn btn-primary" onClick={loadDemo} disabled={loadingDemo}>
              {loadingDemo ? "正在运行智能体…" : "载入示例数据"} <Icon name="arrowRight" size={16} />
            </button>
            <Link className="btn btn-secondary" to="/app/resumes">
              添加我的简历
            </Link>
          </div>
        </div>
      </div>
    );
  }

  const { stats } = data;
  const funnelMax = Math.max(1, ...data.funnel.map((f) => f.count));

  return (
    <div className="page">
      <header className="page-head">
        <div>
          <h1>总览</h1>
          <p>你的求职进度与智能体动态</p>
        </div>
        <div className="page-actions">
          <button className="btn btn-secondary btn-sm" onClick={reload} aria-label="刷新">
            <Icon name="refresh" size={16} />
          </button>
          <button className="btn btn-primary btn-sm" onClick={() => setShowRun(true)}>
            <Icon name="play" size={14} /> 全流程评审
          </button>
        </div>
      </header>

      <div className="stat-grid">
        <div className="stat-card">
          <span className="stat-icon tone-blue">
            <Icon name="chart" size={19} />
          </span>
          <div className="stat-label">平均 ATS 分</div>
          <div className="stat-value">{stats.avg_ats ?? "—"}</div>
          <div className="stat-sub">{stats.resume_count} 份简历 · {data.skill_count} 项技能关键词</div>
        </div>
        <div className="stat-card">
          <span className="stat-icon tone-violet">
            <Icon name="kanban" size={19} />
          </span>
          <div className="stat-label">在投岗位</div>
          <div className="stat-value">{stats.active_application_count}</div>
          <div className="stat-sub">共 {stats.application_count} 条投递记录</div>
        </div>
        <div className="stat-card">
          <span className="stat-icon tone-orange">
            <Icon name="mic" size={19} />
          </span>
          <div className="stat-label">面试中</div>
          <div className="stat-value">{stats.interviewing_count}</div>
          <div className="stat-sub">{data.upcoming.length} 项待办即将到期</div>
        </div>
        <div className="stat-card">
          <span className="stat-icon tone-green">
            <Icon name="star" size={19} />
          </span>
          <div className="stat-label">已获 Offer</div>
          <div className="stat-value">{stats.offer_count}</div>
          <div className="stat-sub">面试题已掌握 {stats.mastered_count} / {stats.question_count}</div>
        </div>
      </div>

      <div className="dash-grid">
        <div className="dash-col">
          <section className="card">
            <div className="card-head">
              <h2>求职漏斗</h2>
              <Link className="card-link" to="/app/applications">
                打开看板 <Icon name="chevronRight" size={14} />
              </Link>
            </div>
            <div className="funnel">
              {data.funnel.map((f, i) => (
                <div className="funnel-row" key={f.key}>
                  <span className="funnel-label">{f.label}</span>
                  <div className="funnel-track">
                    <div
                      className="funnel-fill"
                      style={{ width: `${f.count === 0 ? 0 : Math.max(8, (f.count / funnelMax) * 100)}%`, transitionDelay: `${i * 70}ms` }}
                    />
                  </div>
                  <span className="funnel-count">{f.count}</span>
                </div>
              ))}
            </div>
            <div className="card-foot">
              投递转化：{stats.application_count > 0 ? Math.round((stats.offer_count / stats.application_count) * 100) : 0}% 获得 Offer
              {stats.avg_ats !== null && <> · 平均 ATS {stats.avg_ats} 分</>}
            </div>
          </section>

          <section className="card">
            <div className="card-head">
              <h2>最近智能体评审</h2>
              <Link className="card-link" to="/app/runs">
                全部轨迹 <Icon name="chevronRight" size={14} />
              </Link>
            </div>
            {data.recent_runs.length === 0 ? (
              <p className="muted">还没有评审记录。</p>
            ) : (
              <div className="run-list">
                {data.recent_runs.map((run) => {
                  const s = run.output?.summary || {};
                  return (
                    <button className="run-row" key={run.id} onClick={() => navigate(`/app/runs/${run.id}`)}>
                      <span className={`run-dot run-status-${run.status}`}>
                        {run.status === "completed" ? <Icon name="check" size={13} /> : run.status === "failed" ? <Icon name="close" size={13} /> : <Icon name="refresh" size={13} />}
                      </span>
                      <div className="run-row-main">
                        <strong>{run.title}</strong>
                        <small>
                          {KIND_LABEL[run.kind] || run.kind} · {relativeTime(run.created_at)} · {STATUS_LABEL[run.status] || run.status}
                          {run.status === "completed" ? ` · ${formatDuration(run.duration_ms)}` : ""}
                        </small>
                      </div>
                      <div className="run-row-scores">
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
          </section>
        </div>

        <div className="dash-col">
          <section className="card">
            <div className="card-head">
              <h2>技能覆盖</h2>
              <Link className="card-link" to="/app/resumes">
                简历中心 <Icon name="chevronRight" size={14} />
              </Link>
            </div>
            <div className="radar-wrap">
              <Radar data={data.category_coverage} size={270} />
            </div>
            <div className="radar-legend">
              {data.category_coverage.map((c) => (
                <span key={c.category}>
                  {c.category} <strong>{c.count}</strong>
                </span>
              ))}
            </div>
          </section>

          <section className="card">
            <div className="card-head">
              <h2>即将到期</h2>
              <Link className="card-link" to="/app/applications">
                投递看板 <Icon name="chevronRight" size={14} />
              </Link>
            </div>
            {data.upcoming.length === 0 ? (
              <p className="muted">暂无待办。给投递记录添加下一步动作和日期后会出现在这里。</p>
            ) : (
              <div className="upcoming-list">
                {data.upcoming.map((u) => (
                  <div className="upcoming-item" key={u.id}>
                    <div className="upcoming-date">
                      <strong>{daysLabel(u.days_left)}</strong>
                      <small>{formatDateTime(u.next_action_at).slice(5, 10)}</small>
                    </div>
                    <div className="upcoming-main">
                      <strong>
                        {u.company} · {u.title}
                      </strong>
                      <p>{u.next_action}</p>
                    </div>
                    <span className="tag">{stageLabel(u.stage)}</span>
                  </div>
                ))}
              </div>
            )}
          </section>

          {data.latest_matches.length > 0 && (
            <section className="card">
              <div className="card-head">
                <h2>岗位匹配排行</h2>
                <Link className="card-link" to="/app/jobs">
                  全部岗位 <Icon name="chevronRight" size={14} />
                </Link>
              </div>
              <div className="match-rank">
                {data.latest_matches.map((m) => (
                  <button key={m.job_id} className="match-rank-row" onClick={() => navigate("/app/jobs")}>
                    <Ring value={m.score ?? 0} size={44} stroke={5} tone={(m.tone as string) || "good"} animate={false} />
                    <div>
                      <strong>{m.company}</strong>
                      <small>{m.title}</small>
                    </div>
                    <span className="match-rank-verdict">{m.verdict}</span>
                  </button>
                ))}
              </div>
            </section>
          )}
        </div>
      </div>

      {showRun && <NewRunModal open={showRun} onClose={() => setShowRun(false)} />}
      {flash && <div className="toast">{flash}</div>}
    </div>
  );
}