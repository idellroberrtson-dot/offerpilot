import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Icon } from "../../components/Icons";
import { Modal } from "../../components/Modal";
import { Bar, Ring } from "../../components/Ring";
import { api } from "../../lib/api";
import { formatDateTime, relativeTime, scoreTone, SEVERITY_LABEL } from "../../lib/format";
import { useAsync, useFlash } from "../../lib/hooks";
import type { Resume } from "../../lib/types";

export function Resumes() {
  const navigate = useNavigate();
  const { data, loading, error, reload } = useAsync(api.resumes, []);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [showNew, setShowNew] = useState(false);
  const [flash, setFlash] = useFlash();
  const [busy, setBusy] = useState(false);

  const resumes = data ?? [];
  useEffect(() => {
    if (resumes.length && (selectedId === null || !resumes.some((r) => r.id === selectedId))) {
      setSelectedId(resumes[0].id);
    }
    if (!resumes.length) setSelectedId(null);
  }, [resumes, selectedId]);

  const selected = useMemo(() => resumes.find((r) => r.id === selectedId) ?? null, [resumes, selectedId]);
  const audit = selected?.parsed?.audit ?? null;

  const runAudit = async () => {
    if (!selected) return;
    setBusy(true);
    try {
      const run = await api.startRun({ kind: "resume_audit", resume_id: selected.id });
      navigate(`/app/runs/${run.id}`);
    } catch (e: any) {
      setFlash(e.message || "启动失败");
      setBusy(false);
    }
  };

  const remove = async () => {
    if (!selected) return;
    if (!window.confirm(`确定删除简历「${selected.title}」吗？`)) return;
    try {
      await api.deleteResume(selected.id);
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
          <h1>简历中心</h1>
          <p>解析结构、诊断问题，并持续追踪 ATS 得分</p>
        </div>
        <div className="page-actions">
          <button className="btn btn-primary btn-sm" onClick={() => setShowNew(true)}>
            <Icon name="plus" size={15} /> 新建简历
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
          {resumes.map((r) => (
            <button
              key={r.id}
              className={`resume-item ${r.id === selectedId ? "is-active" : ""}`}
              onClick={() => setSelectedId(r.id)}
            >
              <div className="resume-item-top">
                <strong>{r.title}</strong>
                {r.ats_score !== null ? (
                  <span className={`score-badge tone-${scoreTone(r.ats_score)}`}>{r.ats_score}</span>
                ) : (
                  <span className="score-badge tone-none">未诊断</span>
                )}
              </div>
              <small>
                {r.file_name ? r.file_name : "文本粘贴"} · {relativeTime(r.updated_at)}
              </small>
              <div className="resume-item-skills">
                {(r.parsed?.skills ?? []).slice(0, 4).map((s) => (
                  <span className="chip chip-xs" key={s.name}>
                    {s.name}
                  </span>
                ))}
              </div>
            </button>
          ))}
          {!loading && resumes.length === 0 && (
            <div className="split-empty">
              <Icon name="doc" size={22} />
              <p>还没有简历。点击右上角「新建简历」，粘贴文本或上传 PDF / DOCX。</p>
            </div>
          )}
        </aside>

        <section className="split-detail">
          {!selected && <div className="empty-card">选择或新建一份简历，开始诊断。</div>}

          {selected && (
            <>
              <div className="detail-hero card">
                <div className="detail-hero-main">
                  <div className="detail-title-row">
                    <h2>{selected.title}</h2>
                    <span className="tag">{selected.file_name ?? "文本简历"}</span>
                  </div>
                  <p className="detail-sub">
                    更新于 {formatDateTime(selected.updated_at)} · {selected.parsed?.stats?.chars ?? selected.content.length} 字 ·{" "}
                    {selected.parsed?.stats?.skill_count ?? 0} 项技能关键词
                  </p>
                  <div className="detail-actions">
                    <button className="btn btn-primary btn-sm" onClick={runAudit} disabled={busy}>
                      <Icon name="play" size={14} /> {busy ? "正在启动…" : audit ? "重新诊断简历" : "运行简历诊断"}
                    </button>
                    <button className="btn btn-danger-ghost btn-sm" onClick={remove}>
                      <Icon name="trash" size={15} /> 删除
                    </button>
                  </div>
                  {audit && (
                    <div className="strength-chips">
                      {audit.strengths.map((s) => (
                        <span className="strength-chip" key={s}>
                          <Icon name="check" size={13} /> {s}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
                <div className="detail-hero-ring">
                  <Ring value={audit?.score ?? 0} size={136} stroke={10} tone={audit ? scoreTone(audit.score) : "neutral"} label={audit ? `${audit.grade} · ${audit.grade_code}` : "尚未诊断"} suffix={audit ? "" : undefined} />
                </div>
              </div>

              {!audit && (
                <div className="card hint-card">
                  <span className="hint-icon">
                    <Icon name="spark" size={20} />
                  </span>
                  <div>
                    <h3>这份简历还没有诊断结果</h3>
                    <p>点击「运行简历诊断」，智能体会解析简历结构，从 8 个维度给出 ATS 评分、问题清单与具体改法，整个过程约 1 秒。</p>
                  </div>
                </div>
              )}

              {audit && (
                <>
                  <div className="card">
                    <div className="card-head">
                      <h2>八维评分</h2>
                      <span className="card-meta">{audit.summary}</span>
                    </div>
                    <div className="dim-grid">
                      {audit.dimensions.map((d, i) => (
                        <div className="dim-item" key={d.key}>
                          <div className="dim-head">
                            <span>{d.label}</span>
                            <strong>
                              {d.score}
                              <small>/{d.max}</small>
                            </strong>
                          </div>
                          <Bar value={d.score} max={d.max} tone={d.score / d.max >= 0.8 ? "green" : d.score / d.max >= 0.5 ? "blue" : "orange"} delay={i * 60} />
                          <small className="dim-comment">{d.comment}</small>
                        </div>
                      ))}
                    </div>
                  </div>

                  <div className="card">
                    <div className="card-head">
                      <h2>问题与改法</h2>
                      <span className="card-meta">{audit.issues.length} 个改进项</span>
                    </div>
                    {audit.issues.length === 0 ? (
                      <p className="muted">太好了，暂时没有发现明显问题。</p>
                    ) : (
                      <div className="issue-list">
                        {audit.issues.map((issue) => (
                          <div className={`issue issue-${issue.severity}`} key={issue.id}>
                            <div className="issue-head">
                              <span className={`pill pill-${issue.severity === "high" ? "red" : issue.severity === "medium" ? "orange" : "gray"}`}>
                                {SEVERITY_LABEL[issue.severity]}
                              </span>
                              <h3>{issue.title}</h3>
                            </div>
                            <p className="issue-detail">{issue.detail}</p>
                            <div className="issue-fix">
                              <Icon name="wand" size={15} />
                              <span>{issue.fix}</span>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  <div className="card">
                    <div className="card-head">
                      <h2>技能关键词</h2>
                      <span className="card-meta">共识别 {selected.parsed?.skills?.length ?? 0} 项</span>
                    </div>
                    <div className="skill-groups">
                      {(selected.parsed?.category_coverage ?? []).map((g) => (
                        <div className="skill-group" key={g.category}>
                          <span className="skill-group-label">
                            {g.category} <small>{g.count}</small>
                          </span>
                          <div className="chips">
                            {g.skills.map((name) => (
                              <span className="chip" key={name}>
                                {name}
                              </span>
                            ))}
                            {g.count === 0 && <span className="muted-small">暂无</span>}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>

                  <div className="card">
                    <div className="card-head">
                      <h2>基本信息</h2>
                    </div>
                    <div className="contact-row">
                      <span>
                        <Icon name="mail" size={15} /> {selected.parsed?.contact?.email ?? "未识别到邮箱"}
                      </span>
                      <span>
                        <Icon name="phone" size={15} /> {selected.parsed?.contact?.phone ?? "未识别到手机号"}
                      </span>
                      {(selected.parsed?.contact?.links ?? []).map((l) => (
                        <span key={l}>
                          <Icon name="link" size={15} /> {l}
                        </span>
                      ))}
                    </div>
                  </div>
                </>
              )}
            </>
          )}
        </section>
      </div>

      <NewResumeModal
        open={showNew}
        onClose={() => setShowNew(false)}
        onCreated={async (resume: Resume) => {
          setShowNew(false);
          await reload();
          setSelectedId(resume.id);
        }}
      />
      {flash && <div className="toast">{flash}</div>}
    </div>
  );
}

function NewResumeModal({ open, onClose, onCreated }: { open: boolean; onClose: () => void; onCreated: (r: Resume) => void }) {
  const [tab, setTab] = useState<"paste" | "upload">("paste");
  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (open) {
      setTab("paste");
      setTitle("");
      setContent("");
      setFile(null);
      setError(null);
    }
  }, [open]);

  const submit = async () => {
    setError(null);
    setBusy(true);
    try {
      if (tab === "paste") {
        if (!title.trim()) throw new Error("请填写简历名称");
        if (content.trim().length < 20) throw new Error("简历内容至少需要 20 个字");
        const resume = await api.createResume({ title: title.trim(), content });
        onCreated(resume);
      } else {
        if (!file) throw new Error("请选择 .pdf / .docx / .txt / .md 文件");
        const resume = await api.uploadResume(file, title.trim() || undefined);
        onCreated(resume);
      }
    } catch (e: any) {
      setError(e.message || "创建失败");
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal open={open} onClose={onClose} title="新建简历" subtitle="名字只用于区分版本，比如「主简历」「前端版」。" wide>
      <div className="form">
        <div className="segmented">
          <button type="button" className={tab === "paste" ? "is-active" : ""} onClick={() => setTab("paste")}>
            粘贴文本
          </button>
          <button type="button" className={tab === "upload" ? "is-active" : ""} onClick={() => setTab("upload")}>
            上传文件
          </button>
        </div>
        <label className="field">
          <span>简历名称</span>
          <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="例如：林知远 · 后端开发主简历" maxLength={120} />
        </label>
        {tab === "paste" ? (
          <label className="field">
            <span>简历内容</span>
            <textarea
              value={content}
              onChange={(e) => setContent(e.target.value)}
              rows={12}
              placeholder={"把简历全文粘贴到这里…\n建议包含：求职意向、教育背景、专业技能、实习 / 项目经历"}
            />
          </label>
        ) : (
          <label className="field">
            <span>选择文件（≤ 5MB）</span>
            <div className="file-drop">
              <Icon name="upload" size={22} />
              <strong>{file ? file.name : "点击选择 .pdf / .docx / .txt / .md"}</strong>
              <input
                type="file"
                accept=".pdf,.docx,.txt,.md,.markdown"
                onChange={(e) => setFile(e.target.files?.[0] ?? null)}
              />
            </div>
          </label>
        )}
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
            {busy ? "正在解析…" : "保存并解析"} <Icon name="arrowRight" size={16} />
          </button>
        </div>
      </div>
    </Modal>
  );
}