import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../lib/api";
import { Icon } from "./Icons";
import { Modal } from "./Modal";

export function NewRunModal({ open, onClose, defaultKind = "full_review" }: { open: boolean; onClose: () => void; defaultKind?: string }) {
  const navigate = useNavigate();
  const [resumes, setResumes] = useState<Awaited<ReturnType<typeof api.resumes>>>([]);
  const [jobs, setJobs] = useState<Awaited<ReturnType<typeof api.jobs>>>([]);
  const [kind, setKind] = useState(defaultKind);
  const [resumeId, setResumeId] = useState<number | "">("");
  const [jobId, setJobId] = useState<number | "">("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setError(null);
    setKind(defaultKind);
    Promise.all([api.resumes(), api.jobs()])
      .then(([rs, js]) => {
        setResumes(rs);
        setJobs(js);
        if (rs.length) setResumeId((prev) => (prev === "" ? rs[0].id : prev));
        if (js.length) setJobId((prev) => (prev === "" ? js[0].id : prev));
      })
      .catch((e) => setError(e.message));
  }, [open, defaultKind]);

  const needsJob = kind !== "resume_audit";

  const submit = async () => {
    if (resumeId === "") {
      setError("请先选择一份简历");
      return;
    }
    if (needsJob && jobId === "") {
      setError("请选择一个目标岗位");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const run = await api.startRun({ kind, resume_id: Number(resumeId), job_id: needsJob ? Number(jobId) : null });
      onClose();
      navigate(`/app/runs/${run.id}`);
    } catch (e: any) {
      setError(e.message || "启动失败");
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal open={open} onClose={onClose} title="新建智能体评审" subtitle="选择评审类型、简历与目标岗位，智能体会依次接力执行。">
      <div className="form">
        <label className="field">
          <span>评审类型</span>
          <div className="choice-row">
            {[
              { key: "full_review", label: "全流程评审", hint: "5 个智能体" },
              { key: "resume_audit", label: "仅简历诊断", hint: "1 个智能体" },
              { key: "job_match", label: "仅岗位匹配", hint: "1 个智能体" },
            ].map((k) => (
              <button
                type="button"
                key={k.key}
                className={`choice ${kind === k.key ? "is-active" : ""}`}
                onClick={() => setKind(k.key)}
              >
                <strong>{k.label}</strong>
                <small>{k.hint}</small>
              </button>
            ))}
          </div>
        </label>
        <label className="field">
          <span>简历</span>
          <select value={resumeId} onChange={(e) => setResumeId(e.target.value ? Number(e.target.value) : "")}>
            <option value="">请选择简历</option>
            {resumes.map((r) => (
              <option key={r.id} value={r.id}>
                {r.title}
                {r.ats_score !== null ? `（ATS ${r.ats_score}）` : ""}
              </option>
            ))}
          </select>
        </label>
        {needsJob && (
          <label className="field">
            <span>目标岗位</span>
            <select value={jobId} onChange={(e) => setJobId(e.target.value ? Number(e.target.value) : "")}>
              <option value="">请选择岗位</option>
              {jobs.map((j) => (
                <option key={j.id} value={j.id}>
                  {j.company} · {j.title}
                </option>
              ))}
            </select>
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
            {busy ? "正在启动…" : "开始评审"} <Icon name="arrowRight" size={16} />
          </button>
        </div>
      </div>
    </Modal>
  );
}