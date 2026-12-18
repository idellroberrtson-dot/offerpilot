import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Icon } from "../../components/Icons";
import { Modal } from "../../components/Modal";
import { Bar, Ring } from "../../components/Ring";
import { api } from "../../lib/api";
import { useAsync, useFlash } from "../../lib/hooks";
import type { Job } from "../../lib/types";

export function Jobs() {
  const navigate = useNavigate();
  const { data, loading, error, reload } = useAsync(() => Promise.all([api.jobs(), api.resumes(), api.runs(50)]), []);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [resumeId, setResumeId] = useState<number | "">("");
  const [showNew, setShowNew] = useState(false);
  const [flash, setFlash] = useFlash();
  const [busy, setBusy] = useState(false);

  const jobs = data?.[0] ?? [];
  const resumes = data?.[1] ?? [];
  const runs = data?.[2] ?? [];

  useEffect(() => {
    if (jobs.length && (selectedId === null || !jobs.some((j) => j.id === selectedId))) setSelectedId(jobs[0].id);
    if (!jobs.length) setSelectedId(null);
  }, [jobs, selectedId]);

  const selected = useMemo(() => jobs.find((j) => j.id === selectedId) ?? null, [jobs, selectedId]);
  const lastMatch = selected?.parsed?.last_match ?? null;

  useEffect(() => {
    if (!selected) return;
    const lm = selected.parsed?.last_match;
    if (lm?.resume_id && resumes.some((r) => r.id === lm.resume_id)) setResumeId(lm.resume_id);
    else if (resumes.length) setResumeId((prev) => (prev === "" ? resumes[0].id : prev));
  }, [selected, resumes]);

  const latestRun = useMemo(() => {
    if (!selected) return null;
    return runs.find((r) => r.job_id === selected.id && r.kind === "full_review" && r.status === "completed") ?? null;
  }, [runs, selected]);

  const matchIsForSelectedResume = lastMatch && resumeId !== "" && lastMatch.resume_id === resumeId;

  const startReview = async (kind: "full_review" | "job_match") => {
    if (!selected) return;
    if (resumeId === "") {
      setFlash("请先选择一份简历，或到简历中心新建简历");
      return;
    }
    setBusy(true);
    try {
      const run = await api.startRun({ kind, resume_id: Number(resumeId), job_id: selected.id });
      navigate(`/app/runs/${run.id}`);
    } catch (e: any) {
      setFlash(e.message || "启动失败");
      setBusy(false);
    }
  };

  const remove = async () => {
    if (!selected) return;
    if (!window.confirm(`确定删除岗位「${selected.company} · ${selected.title}」吗？关联的投递记录也会被删除。`)) return;
    try {
      await api.deleteJob(selected.id);
      setSelectedId(null);
      await reload();
    } catch (e: any) {
      setFlash(e.message || "删除失败");
    }
  };

  return (
    <div className="page">
      <header className="page-head">
        <div>
          <h1>岗位匹配</h1>
          <p>拆解 JD 要求，与简历逐项对照，找到最值得投递的岗位</p>
        </div>
        <div className="page-actions">
          <button className="btn btn-primary btn-sm" onClick={() => setShowNew(true)}>
            <Icon name="plus" size={15} /> 添加岗位
          </button>
        </div>
      </header>

      {error && (
        <div className="form-error">
          <Icon name="alert" size={15} /> {error}
        </div>
      )}

      <div className="split">
        <aside className="split-list">
          {loading && !data && <div className="skeleton skeleton-row" />}
          {jobs.map((j) => {
            const lm = j.parsed?.last_match;
            return (
              <button key={j.id} className={`job-item ${j.id === selectedId ? "is-active" : ""}`} onClick={() => setSelectedId(j.id)}>
                <div className="job-item-top">
                  <span className="job-company">{j.company}</span>
                  {lm ? <span className={`score-badge tone-${lm.tone}`}>{lm.score}</span> : <span className="score-badge tone-none">未匹配</span>}
                </div>
                <strong>{j.title}</strong>
                <small>
                  {[j.location, j.salary].filter(Boolean).join(" · ") || "未填写地点与薪资"}
                </small>
                <div className="resume-item-skills">
                  {(j.parsed?.required ?? []).slice(0, 4).map((s) => (
                    <span className="chip chip-xs" key={s}>
                      {s}
                    </span>
                  ))}
                  {(j.parsed?.required?.length ?? 0) > 4 && <span className="chip chip-xs chip-more">+{(j.parsed?.required?.length ?? 0) - 4}</span>}
                </div>
              </button>
            );
          })}
          {!loading && jobs.length === 0 && (
            <div className="split-empty">
              <Icon name="target" size={22} />
              <p>还没有岗位。点击右上角「添加岗位」，粘贴一份 JD 即可开始匹配。</p>
            </div>
          )}
        </aside>

        <section className="split-detail">
          {!selected && <div className="empty-card">选择或添加一个岗位，开始匹配。</div>}

          {selected && (
            <>
              <div className="detail-hero card">
                <div className="detail-hero-main">
                  <span className="job-company">{selected.company}</span>
                  <div className="detail-title-row">
                    <h2>{selected.title}</h2>
                    <span className="tag">{selected.parsed?.seniority || "招聘类型未识别"}</span>
                  </div>
                  <p className="detail-sub">
                    {[selected.location, selected.salary].filter(Boolean).join(" · ") || "地点与薪资未填写"} · 识别到{" "}
                    {selected.parsed?.required?.length ?? 0} 项必备技能、{selected.parsed?.bonus?.length ?? 0} 项加分技能
                  </p>
                  <div className="detail-actions">
                    <select className="inline-select" value={resumeId} onChange={(e) => setResumeId(e.target.value ? Number(e.target.value) : "")}>
                      <option value="">选择简历</option>
                      {resumes.map((r) => (
                        <option key={r.id} value={r.id}>
                          {r.title}
                        </option>
                      ))}
                    </select>
                    <button className="btn btn-primary btn-sm" onClick={() => startReview("full_review")} disabled={busy}>
                      <Icon name="play" size={14} /> 全流程评审
                    </button>
                    <button className="btn btn-secondary btn-sm" onClick={() => startReview("job_match")} disabled={busy}>
                      仅匹配
                    </button>
                    <button className="btn btn-danger-ghost btn-sm" onClick={remove}>
                      <Icon name="trash" size={15} />
                    </button>
                  </div>
                </div>
                {lastMatch && matchIsForSelectedResume ? (
                  <div className="detail-hero-ring">
                    <Ring value={lastMatch.score} size={136} stroke={10} tone={lastMatch.tone} label="匹配得分" />
                  </div>
                ) : (
                  <div className="detail-hero-ring">
                    <Ring value={0} size={136} stroke={10} tone="neutral" label="待匹配" />
                  </div>
                )}
              </div>

              {lastMatch && matchIsForSelectedResume && (
                <>
                  <div className="card">
                    <div className="card-head">
                      <h2>匹配结论</h2>
                      <span className="card-meta">基于简历「{lastMatch.resume_title}」</span>
                    </div>
                    <div className="verdict-row">
                      <span className={`pill pill-${lastMatch.tone === "excellent" ? "green" : lastMatch.tone === "good" ? "blue" : lastMatch.tone === "stretch" ? "orange" : "red"}`}>
                        {lastMatch.verdict}
                      </span>
                      <p>{lastMatch.summary}</p>
                    </div>
                    {lastMatch.dimensions && (
                      <div className="dim-grid dim-grid-2">
                        {lastMatch.dimensions.map((d, i) => (
                          <div className="dim-item" key={d.key}>
                            <div className="dim-head">
                              <span>{d.label}</span>
                              <strong>
                                {d.score}
                                <small>/{d.max}</small>
                              </strong>
                            </div>
                            <Bar value={d.score} max={d.max} tone={d.score / d.max >= 0.8 ? "green" : d.score / d.max >= 0.5 ? "blue" : "orange"} delay={i * 70} />
                            <small className="dim-comment">{d.comment}</small>
                          </div>
                        ))}
                      </div>
                    )}
                    {latestRun && (
                      <div className="card-foot">
                        想要定制改写建议与面试题？
                        <Link to={`/app/runs/${latestRun.id}`} className="card-link">
                          打开完整评审 <Icon name="chevronRight" size={14} />
                        </Link>
                      </div>
                    )}
                  </div>

                  <div className="card">
                    <div className="card-head">
                      <h2>技能对照</h2>
                      <span className="card-meta">覆盖率 {Math.round((lastMatch.coverage ?? 0) * 100)}%</span>
                    </div>
                    <div className="chips-block">
                      <span className="ap-caption">已命中 · 必备</span>
                      <div className="chips">
                        {(lastMatch.matched_required ?? []).map((s) => (
                          <span className="chip chip-matched" key={s}>
                            <Icon name="check" size={12} /> {s}
                          </span>
                        ))}
                        {(lastMatch.matched_required ?? []).length === 0 && <span className="muted-small">暂无命中</span>}
                      </div>
                      {(lastMatch.missing_required ?? []).length > 0 && (
                        <>
                          <span className="ap-caption">缺失 · 必备</span>
                          <div className="chips">
                            {lastMatch.missing_required.map((s) => (
                              <span className="chip chip-gap" key={s}>
                                {s}
                              </span>
                            ))}
                          </div>
                        </>
                      )}
                      {(lastMatch.matched_bonus ?? []).length > 0 && (
                        <>
                          <span className="ap-caption">已命中 · 加分</span>
                          <div className="chips">
                            {(lastMatch.matched_bonus ?? []).map((s) => (
                              <span className="chip chip-key" key={s}>
                                + {s}
                              </span>
                            ))}
                          </div>
                        </>
                      )}
                      {(lastMatch.missing_bonus ?? []).length > 0 && (
                        <>
                          <span className="ap-caption">缺失 · 加分</span>
                          <div className="chips">
                            {(lastMatch.missing_bonus ?? []).map((s) => (
                              <span className="chip" key={s}>
                                {s}
                              </span>
                            ))}
                          </div>
                        </>
                      )}
                    </div>
                  </div>

                  {(lastMatch.gaps ?? []).length > 0 && (
                    <div className="card">
                      <div className="card-head">
                        <h2>差距与补齐建议</h2>
                        <span className="card-meta">{lastMatch.gaps!.length} 项</span>
                      </div>
                      <div className="gap-list">
                        {lastMatch.gaps!.map((g) => (
                          <div className="gap-item" key={g.skill}>
                            <div className="gap-head">
                              <strong>{g.skill}</strong>
                              <span className={`pill pill-${g.importance === "必备" ? "red" : "violet"}`}>{g.importance}</span>
                              <span className="tag">{g.category}</span>
                            </div>
                            <p>{g.advice}</p>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </>
              )}

              {(!lastMatch || !matchIsForSelectedResume) && (
                <div className="card hint-card">
                  <span className="hint-icon">
                    <Icon name="spark" size={20} />
                  </span>
                  <div>
                    <h3>{lastMatch ? "这份简历还没有为该岗位做过匹配" : "这个岗位还没有匹配结果"}</h3>
                    <p>
                      {lastMatch ? `最近一次匹配基于「${lastMatch.resume_title}」，当前选择的简历不同。` : "选择一份简历并点击「全流程评审」或「仅匹配」，智能体会拆解 JD 技能并与简历逐项对照。"}
                    </p>
                  </div>
                </div>
              )}

              <div className="card">
                <div className="card-head">
                  <h2>JD 关键词</h2>
                  <span className="card-meta">岗位方向：{(selected.parsed?.tracks ?? []).join("、") || "通用"}</span>
                </div>
                <div className="chips">
                  {(selected.parsed?.keywords ?? []).map((k) => (
                    <span className="chip" key={k}>
                      {k}
                    </span>
                  ))}
                  {(selected.parsed?.keywords ?? []).length === 0 && <span className="muted-small">未提取到额外关键词</span>}
                </div>
                <details className="jd-details">
                  <summary>
                    查看原始 JD <Icon name="chevronDown" size={15} />
                  </summary>
                  <pre>{selected.description}</pre>
                </details>
              </div>
            </>
          )}
        </section>
      </div>

      <NewJobModal
        open={showNew}
        onClose={() => setShowNew(false)}
        onCreated={async (job: Job) => {
          setShowNew(false);
          await reload();
          setSelectedId(job.id);
        }}
      />
      {flash && <div className="toast">{flash}</div>}
    </div>
  );
}

function NewJobModal({ open, onClose, onCreated }: { open: boolean; onClose: () => void; onCreated: (j: Job) => void }) {
  const [form, setForm] = useState({ company: "", title: "", location: "", salary: "", description: "" });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (open) {
      setForm({ company: "", title: "", location: "", salary: "", description: "" });
      setError(null);
    }
  }, [open]);

  const update = (key: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) =>
    setForm((f) => ({ ...f, [key]: e.target.value }));

  const submit = async () => {
    setError(null);
    if (!form.company.trim() || !form.title.trim()) {
      setError("请填写公司与岗位名称");
      return;
    }
    if (form.description.trim().length < 20) {
      setError("JD 内容至少需要 20 个字");
      return;
    }
    setBusy(true);
    try {
      const job = await api.createJob({
        company: form.company.trim(),
        title: form.title.trim(),
        location: form.location.trim() || undefined,
        salary: form.salary.trim() || undefined,
        description: form.description,
      });
      onCreated(job);
    } catch (e: any) {
      setError(e.message || "创建失败");
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal open={open} onClose={onClose} title="添加目标岗位" subtitle="粘贴 JD 全文，智能体会自动识别必备技能、加分项与岗位方向。" wide>
      <div className="form">
        <div className="form-row">
          <label className="field">
            <span>公司</span>
            <input value={form.company} onChange={update("company")} placeholder="例如：星云智能" maxLength={120} />
          </label>
          <label className="field">
            <span>岗位名称</span>
            <input value={form.title} onChange={update("title")} placeholder="例如：AI Agent 后端开发工程师" maxLength={120} />
          </label>
        </div>
        <div className="form-row">
          <label className="field">
            <span>工作地点（选填）</span>
            <input value={form.location} onChange={update("location")} placeholder="例如：西安" />
          </label>
          <label className="field">
            <span>薪资范围（选填）</span>
            <input value={form.salary} onChange={update("salary")} placeholder="例如：15-25K · 14薪" />
          </label>
        </div>
        <label className="field">
          <span>岗位描述（JD）</span>
          <textarea value={form.description} onChange={update("description")} rows={11} placeholder="粘贴岗位职责与任职要求全文…" />
        </label>
        {error && (
          <div className="form-error">
            <Icon name="alert" size={15} /> {error}
          </div>
        )}
        <div className="modal-actions">
          <button className="btn btn-secondary" onClick={onClose} type="button">
            取消
          </button>
          <button className="btn btn-primary" onClick={submit} disabled={busy} type="button">
            {busy ? "正在解析…" : "保存岗位"} <Icon name="arrowRight" size={16} />
          </button>
        </div>
      </div>
    </Modal>
  );
}