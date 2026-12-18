import { useEffect, useMemo, useState } from "react";
import { Icon } from "../../components/Icons";
import { Modal } from "../../components/Modal";
import { api } from "../../lib/api";
import { daysLabel, formatShortDate, PRIORITY_LABEL, STAGES, stageLabel, toLocalInputValue } from "../../lib/format";
import { useAsync, useFlash } from "../../lib/hooks";
import type { Application } from "../../lib/types";

interface FormState {
  job_id: number | "";
  stage: string;
  priority: "high" | "medium" | "low";
  next_action: string;
  next_action_at: string;
  notes: string;
}

const EMPTY_FORM: FormState = { job_id: "", stage: "wishlist", priority: "medium", next_action: "", next_action_at: "", notes: "" };

export function Applications() {
  const { data, setData, loading, error, reload } = useAsync(() => Promise.all([api.applications(), api.jobs()]), []);
  const [dragId, setDragId] = useState<number | null>(null);
  const [dragOver, setDragOver] = useState<string | null>(null);
  const [editing, setEditing] = useState<Application | null>(null);
  const [showNew, setShowNew] = useState(false);
  const [flash, setFlash] = useFlash();

  const apps = data?.[0] ?? [];
  const jobs = data?.[1] ?? [];

  const move = async (appId: number, stage: string) => {
    const target = apps.find((a) => a.id === appId);
    if (!target || target.stage === stage) return;
    if (data) {
      setData([apps.map((a) => (a.id === appId ? { ...a, stage } : a)), jobs]);
    }
    try {
      const updated = await api.updateApplication(appId, { stage });
      if (data) setData([apps.map((a) => (a.id === appId ? updated : a)), jobs]);
      setFlash(`已移动到「${stageLabel(stage)}」`);
    } catch (e: any) {
      setFlash(e.message || "更新失败");
      await reload();
    }
  };

  const grouped = useMemo(() => {
    const map: Record<string, Application[]> = {};
    STAGES.forEach((s) => (map[s.key] = []));
    apps.forEach((a) => {
      if (!map[a.stage]) map[a.stage] = [];
      map[a.stage].push(a);
    });
    return map;
  }, [apps]);

  return (
    <div className="page page-kanban">
      <header className="page-head">
        <div>
          <h1>投递看板</h1>
          <p>拖拽卡片更新阶段，随手记下下一次动作与截止日期</p>
        </div>
        <div className="page-actions">
          <button
            className="btn btn-primary btn-sm"
            onClick={() => {
              if (jobs.length === 0) {
                setFlash("请先在「岗位匹配」添加至少一个岗位");
                return;
              }
              setShowNew(true);
            }}
          >
            <Icon name="plus" size={15} /> 添加投递
          </button>
        </div>
      </header>

      {error && (
        <div className="form-error">
          <Icon name="alert" size={15} /> {error}
        </div>
      )}

      {loading && !data && <div className="skeleton skeleton-card" />}

      {data && apps.length === 0 && (
        <div className="welcome-card">
          <span className="welcome-icon">
            <Icon name="kanban" size={26} />
          </span>
          <h2>看板还是空的</h2>
          <p>把想投、已投、面试中和拿到 Offer 的岗位都放进来，六个阶段一目了然。</p>
          <div className="welcome-actions">
            <button
              className="btn btn-primary"
              onClick={() => {
                if (jobs.length === 0) setFlash("请先在「岗位匹配」添加至少一个岗位");
                else setShowNew(true);
              }}
            >
              添加第一条投递
            </button>
          </div>
        </div>
      )}

      {data && (
        <div className="kanban">
          {STAGES.map((stage) => (
            <div
              key={stage.key}
              className={`kanban-col ${dragOver === stage.key ? "is-over" : ""}`}
              onDragOver={(e) => {
                e.preventDefault();
                setDragOver(stage.key);
              }}
              onDragLeave={() => setDragOver((cur) => (cur === stage.key ? null : cur))}
              onDrop={(e) => {
                e.preventDefault();
                setDragOver(null);
                if (dragId !== null) void move(dragId, stage.key);
                setDragId(null);
              }}
            >
              <div className="kanban-col-head">
                <span className={`dot dot-${stage.tone}`} />
                <span>{stage.label}</span>
                <em>{grouped[stage.key]?.length ?? 0}</em>
              </div>
              <div className="kanban-cards">
                {(grouped[stage.key] ?? []).map((app) => (
                  <article
                    key={app.id}
                    className={`kanban-card ${dragId === app.id ? "is-dragging" : ""}`}
                    draggable
                    onDragStart={(e) => {
                      setDragId(app.id);
                      e.dataTransfer.effectAllowed = "move";
                    }}
                    onDragEnd={() => {
                      setDragId(null);
                      setDragOver(null);
                    }}
                    onClick={() => setEditing(app)}
                  >
                    <div className="kanban-card-top">
                      <span className="job-company">{app.job?.company ?? "未知公司"}</span>
                      <span className={`priority priority-${app.priority}`}>{PRIORITY_LABEL[app.priority]}优先</span>
                    </div>
                    <strong>{app.job?.title ?? "未知岗位"}</strong>
                    {app.job?.match && (
                      <span className="kanban-match">
                        <Icon name="target" size={12} /> 匹配 {app.job.match.score}
                      </span>
                    )}
                    {app.next_action && (
                      <div className="kanban-next">
                        <Icon name="clock" size={13} />
                        <div>
                          <p>{app.next_action}</p>
                          {app.next_action_at && <small>{formatShortDate(app.next_action_at)} · {daysLabel(daysUntil(app.next_action_at))}</small>}
                        </div>
                      </div>
                    )}
                    {app.notes && <p className="kanban-notes">{app.notes}</p>}
                  </article>
                ))}
                {(grouped[stage.key]?.length ?? 0) === 0 && <div className="kanban-empty">拖到这里</div>}
              </div>
            </div>
          ))}
        </div>
      )}

      {showNew && data && (
        <ApplicationModal
          title="添加投递"
          jobs={jobs.filter((j) => !apps.some((a) => a.job_id === j.id))}
          initial={{ ...EMPTY_FORM, job_id: jobs.find((j) => !apps.some((a) => a.job_id === j.id))?.id ?? "" }}
          onClose={() => setShowNew(false)}
          onSubmit={async (form) => {
            await api.createApplication({
              job_id: Number(form.job_id),
              stage: form.stage,
              priority: form.priority,
              next_action: form.next_action || null,
              next_action_at: form.next_action_at ? new Date(form.next_action_at).toISOString() : null,
              notes: form.notes || null,
            });
            setShowNew(false);
            setFlash("已添加到投递看板");
            await reload();
          }}
        />
      )}

      {editing && (
        <ApplicationModal
          title="编辑投递"
          jobs={jobs}
          lockJob
          initial={{
            job_id: editing.job_id,
            stage: editing.stage,
            priority: editing.priority,
            next_action: editing.next_action ?? "",
            next_action_at: editing.next_action_at ? toLocalInputValue(new Date(editing.next_action_at)) : "",
            notes: editing.notes ?? "",
          }}
          onClose={() => setEditing(null)}
          onDelete={async () => {
            if (!window.confirm("确定删除这条投递记录吗？")) return;
            await api.deleteApplication(editing.id);
            setEditing(null);
            setFlash("已删除投递记录");
            await reload();
          }}
          onSubmit={async (form) => {
            await api.updateApplication(editing.id, {
              stage: form.stage,
              priority: form.priority,
              next_action: form.next_action || null,
              next_action_at: form.next_action_at ? new Date(form.next_action_at).toISOString() : null,
              notes: form.notes || null,
            });
            setEditing(null);
            setFlash("已保存修改");
            await reload();
          }}
        />
      )}

      {flash && <div className="toast">{flash}</div>}
    </div>
  );
}

function daysUntil(iso: string): number {
  const target = new Date(iso);
  const now = new Date();
  const start = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  const end = new Date(target.getFullYear(), target.getMonth(), target.getDate());
  return Math.round((end.getTime() - start.getTime()) / 86400000);
}

function ApplicationModal({
  title,
  jobs,
  initial,
  lockJob = false,
  onClose,
  onSubmit,
  onDelete,
}: {
  title: string;
  jobs: { id: number; company: string; title: string }[];
  initial: FormState;
  lockJob?: boolean;
  onClose: () => void;
  onSubmit: (form: FormState) => Promise<void>;
  onDelete?: () => Promise<void>;
}) {
  const [form, setForm] = useState<FormState>(initial);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => setForm(initial), [initial]);

  const set = <K extends keyof FormState>(key: K, value: FormState[K]) => setForm((f) => ({ ...f, [key]: value }));

  const submit = async () => {
    setError(null);
    if (form.job_id === "") {
      setError("请选择岗位");
      return;
    }
    setBusy(true);
    try {
      await onSubmit(form);
    } catch (e: any) {
      setError(e.message || "保存失败");
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal open onClose={onClose} title={title} subtitle="记录下一步动作与日期，到期前会在总览提醒你。">
      <div className="form">
        {!lockJob && (
          <label className="field">
            <span>岗位</span>
            <select value={form.job_id} onChange={(e) => set("job_id", e.target.value ? Number(e.target.value) : "")}>
              <option value="">请选择岗位</option>
              {jobs.map((j) => (
                <option key={j.id} value={j.id}>
                  {j.company} · {j.title}
                </option>
              ))}
            </select>
          </label>
        )}
        <div className="form-row">
          <label className="field">
            <span>当前阶段</span>
            <select value={form.stage} onChange={(e) => set("stage", e.target.value)}>
              {STAGES.map((s) => (
                <option key={s.key} value={s.key}>
                  {s.label}
                </option>
              ))}
            </select>
          </label>
          <label className="field">
            <span>优先级</span>
            <select value={form.priority} onChange={(e) => set("priority", e.target.value as FormState["priority"])}>
              <option value="high">高</option>
              <option value="medium">中</option>
              <option value="low">低</option>
            </select>
          </label>
        </div>
        <label className="field">
          <span>下一步动作</span>
          <input value={form.next_action} onChange={(e) => set("next_action", e.target.value)} placeholder="例如：准备二面、跟进内推进度" maxLength={200} />
        </label>
        <label className="field">
          <span>截止时间</span>
          <input type="datetime-local" value={form.next_action_at} onChange={(e) => set("next_action_at", e.target.value)} />
        </label>
        <label className="field">
          <span>备注</span>
          <textarea rows={3} value={form.notes} onChange={(e) => set("notes", e.target.value)} placeholder="面试反馈、联系人、投递渠道…" />
        </label>
        {error && (
          <div className="form-error">
            <Icon name="alert" size={15} /> {error}
          </div>
        )}
        <div className="modal-actions modal-actions-split">
          {onDelete ? (
            <button type="button" className="btn btn-danger-ghost" onClick={onDelete}>
              <Icon name="trash" size={15} /> 删除
            </button>
          ) : (
            <span />
          )}
          <div className="modal-actions-right">
            <button className="btn btn-secondary" onClick={onClose} type="button">
              取消
            </button>
            <button className="btn btn-primary" onClick={submit} disabled={busy} type="button">
              {busy ? "保存中…" : "保存"}
            </button>
          </div>
        </div>
      </div>
    </Modal>
  );
}