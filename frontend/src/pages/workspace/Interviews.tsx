import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { Icon } from "../../components/Icons";
import { Ring } from "../../components/Ring";
import { api } from "../../lib/api";
import { useAsync, useFlash } from "../../lib/hooks";
import type { Question } from "../../lib/types";

const CATEGORY_ORDER = ["项目深挖", "技术基础", "行为面试", "反问环节"];

const CATEGORY_TONE: Record<string, string> = {
  项目深挖: "pill-violet",
  技术基础: "pill-blue",
  行为面试: "pill-orange",
  反问环节: "pill-gray",
};

export function Interviews() {
  const { data, loading, error } = useAsync(() => Promise.all([api.jobs(), api.questions()]), []);
  const [jobId, setJobId] = useState<number | "">("");
  const [category, setCategory] = useState<string>("全部");
  const [questions, setQuestions] = useState<Question[]>([]);
  const [openHint, setOpenHint] = useState<number | null>(null);
  const [flash, setFlash] = useFlash();

  const jobs = data?.[0] ?? [];

  useEffect(() => {
    if (data?.[1]) setQuestions(data[1]);
  }, [data]);

  useEffect(() => {
    if (!data) return;
    const [jobList, allQuestions] = data;
    if (!jobList.length) return;
    if (jobId === "" || !jobList.some((j) => j.id === jobId)) {
      const firstWithQuestions = jobList.find((j) => allQuestions.some((q) => q.job_id === j.id));
      setJobId(firstWithQuestions?.id ?? jobList[0].id);
    }
  }, [data, jobId]);

  useEffect(() => setCategory("全部"), [jobId]);

  const scoped = useMemo(() => questions.filter((q) => q.job_id === jobId), [questions, jobId]);
  const categories = useMemo(() => {
    const present = new Set(scoped.map((q) => q.category));
    return ["全部", ...CATEGORY_ORDER.filter((c) => present.has(c)), ...Array.from(present).filter((c) => !CATEGORY_ORDER.includes(c))];
  }, [scoped]);
  const visible = useMemo(() => (category === "全部" ? scoped : scoped.filter((q) => q.category === category)), [scoped, category]);

  const mastered = scoped.filter((q) => q.mastered).length;
  const progress = scoped.length ? Math.round((mastered / scoped.length) * 100) : 0;
  const currentJob = jobs.find((j) => j.id === jobId);

  const toggleMastered = async (q: Question) => {
    const next = !q.mastered;
    setQuestions((prev) => prev.map((item) => (item.id === q.id ? { ...item, mastered: next } : item)));
    try {
      await api.updateQuestion(q.id, next);
    } catch (e: any) {
      setQuestions((prev) => prev.map((item) => (item.id === q.id ? { ...item, mastered: !next } : item)));
      setFlash(e.message || "更新失败");
    }
  };

  return (
    <div className="page">
      <header className="page-head">
        <div>
          <h1>面试教练</h1>
          <p>按岗位生成的针对性题库，附答题框架与简历证据</p>
        </div>
        <div className="page-actions">
          <select className="inline-select" value={jobId} onChange={(e) => setJobId(e.target.value ? Number(e.target.value) : "")}>
            {jobs.map((j) => (
              <option key={j.id} value={j.id}>
                {j.company} · {j.title}
              </option>
            ))}
          </select>
        </div>
      </header>

      {error && (
        <div className="form-error">
          <Icon name="alert" size={15} /> {error}
        </div>
      )}

      {loading && !data && <div className="skeleton skeleton-card" />}

      {data && jobs.length === 0 && (
        <div className="welcome-card">
          <span className="welcome-icon">
            <Icon name="mic" size={26} />
          </span>
          <h2>还没有岗位</h2>
          <p>先到「岗位匹配」添加目标岗位并运行一次全流程评审，面试教练会结合你的简历经历生成题库。</p>
          <div className="welcome-actions">
            <Link className="btn btn-primary" to="/app/jobs">
              去添加岗位
            </Link>
          </div>
        </div>
      )}

      {data && jobs.length > 0 && scoped.length === 0 && (
        <div className="welcome-card">
          <span className="welcome-icon">
            <Icon name="mic" size={26} />
          </span>
          <h2>这个岗位还没有面试题</h2>
          <p>到「岗位匹配」选择「{currentJob?.company} · {currentJob?.title}」，运行一次全流程评审，面试教练会生成 14 道题并存入这里。</p>
          <div className="welcome-actions">
            <Link className="btn btn-primary" to="/app/jobs">
              去岗位匹配
            </Link>
          </div>
        </div>
      )}

      {data && scoped.length > 0 && (
        <>
          <div className="interview-summary card">
            <Ring value={progress} size={92} stroke={8} tone="violet" label="已掌握" suffix="%" />
            <div className="interview-summary-main">
              <h2>
                {currentJob?.company} · {currentJob?.title}
              </h2>
              <p>
                共 {scoped.length} 道题，已掌握 {mastered} 道。按类别练习，点击右侧按钮标记「已掌握」，题库会持续保留你的进度。
              </p>
              <div className="chip-filter">
                {categories.map((c) => (
                  <button key={c} className={`filter-chip ${category === c ? "is-active" : ""}`} onClick={() => setCategory(c)}>
                    {c} <small>{c === "全部" ? scoped.length : scoped.filter((q) => q.category === c).length}</small>
                  </button>
                ))}
              </div>
            </div>
          </div>

          <div className="q-list">
            {visible.map((q) => (
              <article className={`q-card ${q.mastered ? "is-mastered" : ""}`} key={q.id}>
                <div className="q-main">
                  <div className="q-head">
                    <span className={`pill ${CATEGORY_TONE[q.category] ?? "pill-blue"}`}>{q.category}</span>
                    <span className="tag">{q.difficulty}</span>
                    {q.evidence && (
                      <span className="q-evidence-tag">
                        <Icon name="doc" size={12} /> 关联简历 / JD
                      </span>
                    )}
                  </div>
                  <h3>{q.question}</h3>
                  {openHint === q.id && (
                    <div className="q-hint">
                      <div>
                        <Icon name="spark" size={14} />
                        <strong>答题框架</strong>
                      </div>
                      <p>{q.hint}</p>
                      {q.evidence && <blockquote>{q.evidence}</blockquote>}
                    </div>
                  )}
                  <button className="q-toggle" onClick={() => setOpenHint(openHint === q.id ? null : q.id)}>
                    {openHint === q.id ? "收起答题框架" : "查看答题框架"}
                    <Icon name={openHint === q.id ? "chevronUp" : "chevronDown"} size={14} />
                  </button>
                </div>
                <button
                  className={`q-master ${q.mastered ? "is-on" : ""}`}
                  onClick={() => toggleMastered(q)}
                  aria-pressed={q.mastered}
                >
                  <span className="q-master-circle">{q.mastered && <Icon name="check" size={15} strokeWidth={2.4} />}</span>
                  {q.mastered ? "已掌握" : "标记掌握"}
                </button>
              </article>
            ))}
          </div>
        </>
      )}

      {flash && <div className="toast">{flash}</div>}
    </div>
  );
}