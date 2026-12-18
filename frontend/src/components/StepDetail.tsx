import { Link } from "react-router-dom";
import type { AgentStep, Audit, MatchResult, TailorResult, ActionPlan } from "../lib/types";
import { Icon } from "./Icons";
import { Bar } from "./Ring";

export function StepDetailView({ step }: { step: AgentStep }) {
  const d = step.detail || {};

  if (step.agent_key === "resume_analyst" && d.audit) {
    const audit = d.audit as Audit;
    return (
      <div className="sd">
        <div className="sd-dim-grid">
          {audit.dimensions.map((dim, i) => (
            <div className="sd-dim" key={dim.key}>
              <div className="dim-head">
                <span>{dim.label}</span>
                <strong>
                  {dim.score}
                  <small>/{dim.max}</small>
                </strong>
              </div>
              <Bar value={dim.score} max={dim.max} tone={dim.score / dim.max >= 0.8 ? "green" : dim.score / dim.max >= 0.5 ? "blue" : "orange"} delay={i * 50} />
            </div>
          ))}
        </div>
        {audit.issues.length > 0 && (
          <div className="sd-issues">
            {audit.issues.map((issue) => (
              <div className="sd-issue" key={issue.id}>
                <span className={`pill pill-${issue.severity === "high" ? "red" : issue.severity === "medium" ? "orange" : "gray"}`}>{issue.title}</span>
                <div>
                  <p>{issue.detail}</p>
                  <small>
                    <Icon name="wand" size={12} /> {issue.fix}
                  </small>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    );
  }

  if (step.agent_key === "job_matcher" && d.match) {
    const match = d.match as MatchResult;
    return (
      <div className="sd">
        <div className="sd-dim-grid sd-dim-grid-2">
          {match.dimensions.map((dim, i) => (
            <div className="sd-dim" key={dim.key}>
              <div className="dim-head">
                <span>{dim.label}</span>
                <strong>
                  {dim.score}
                  <small>/{dim.max}</small>
                </strong>
              </div>
              <Bar value={dim.score} max={dim.max} tone={dim.score / dim.max >= 0.8 ? "green" : dim.score / dim.max >= 0.5 ? "blue" : "orange"} delay={i * 50} />
              <small className="dim-comment">{dim.comment}</small>
            </div>
          ))}
        </div>
        <div className="chips-block">
          <span className="ap-caption">已命中（{match.matched_required.length}）</span>
          <div className="chips">
            {match.matched_required.map((s) => (
              <span className="chip chip-matched" key={s}>
                <Icon name="check" size={12} /> {s}
              </span>
            ))}
          </div>
          {match.missing_required.length + match.missing_bonus.length > 0 && (
            <>
              <span className="ap-caption">缺失（{match.missing_required.length + match.missing_bonus.length}）</span>
              <div className="chips">
                {match.missing_required.map((s) => (
                  <span className="chip chip-gap" key={s}>
                    {s} · 必备
                  </span>
                ))}
                {match.missing_bonus.map((s) => (
                  <span className="chip" key={s}>
                    {s} · 加分
                  </span>
                ))}
              </div>
            </>
          )}
        </div>
        {match.gaps.length > 0 && (
          <div className="sd-gaps">
            {match.gaps.slice(0, 4).map((g) => (
              <div className="sd-gap" key={g.skill}>
                <strong>{g.skill}</strong>
                <span>{g.advice}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    );
  }

  if (step.agent_key === "resume_tailor" && d.summary_rewrite) {
    const tailor = d as TailorResult;
    return (
      <div className="sd">
        <div className="sd-block">
          <span className="ap-caption">职业概述 · 改写建议</span>
          <p className="ap-quote">{tailor.summary_rewrite}</p>
        </div>
        {tailor.bullet_rewrites?.length > 0 && (
          <div className="sd-rewrites">
            {tailor.bullet_rewrites.map((b, i) => (
              <div className="sd-rewrite" key={i}>
                <div className="sd-rewrite-row sd-rewrite-old">
                  <span>原句</span>
                  <p>{b.original}</p>
                </div>
                <div className="sd-rewrite-row sd-rewrite-new">
                  <span>建议</span>
                  <p>{b.rewritten}</p>
                </div>
                <small className="sd-rewrite-why">
                  <Icon name="spark" size={12} /> {b.why}
                </small>
              </div>
            ))}
          </div>
        )}
        {tailor.keyword_additions?.length > 0 && (
          <div className="chips-block">
            <span className="ap-caption">关键词落位</span>
            <div className="chips">
              {tailor.keyword_additions.map((k) => (
                <span className="chip chip-key" key={k.keyword} title={k.reason}>
                  + {k.keyword} <small>· {k.where}</small>
                </span>
              ))}
            </div>
          </div>
        )}
      </div>
    );
  }

  if (step.agent_key === "interview_coach" && d.questions) {
    const questions = d.questions as { category: string; question: string; hint: string; difficulty: string }[];
    return (
      <div className="sd">
        <div className="sd-q-grid">
          {questions.slice(0, 6).map((q, i) => (
            <div className="sd-q" key={i}>
              <div className="sd-q-head">
                <span className={`pill pill-${q.category === "项目深挖" ? "violet" : q.category === "技术基础" ? "blue" : q.category === "行为面试" ? "orange" : "gray"}`}>{q.category}</span>
                <span className="tag">{q.difficulty}</span>
              </div>
              <p>{q.question}</p>
              <small>
                <Icon name="spark" size={12} /> {q.hint}
              </small>
            </div>
          ))}
        </div>
        <div className="card-foot">
          共生成 {questions.length} 道题，已存入面试题库。
          <Link to="/app/interviews" className="card-link">
            去面试教练查看 <Icon name="chevronRight" size={14} />
          </Link>
        </div>
      </div>
    );
  }

  if (step.agent_key === "action_planner" && d.plan) {
    const plan = d as ActionPlan;
    return (
      <div className="sd">
        <div className="sd-plan-head">
          <div className="sd-plan-score">
            {plan.readiness_score}
            <small>%</small>
          </div>
          <p>{plan.verdict}</p>
        </div>
        <div className="sd-priorities">
          {plan.priorities.map((p, i) => (
            <div className="sd-priority" key={i}>
              <span className={`impact impact-${p.impact === "高" ? "high" : p.impact === "中" ? "mid" : "low"}`}>{p.impact}</span>
              <div>
                <strong>
                  {p.title} <small>· {p.source} · {p.time}</small>
                </strong>
                <p>{p.action}</p>
              </div>
            </div>
          ))}
        </div>
        <div className="sd-week">
          {plan.plan.map((day) => (
            <div className="sd-day" key={day.day}>
              <span>Day {day.day}</span>
              <strong>{day.focus}</strong>
              <small>{day.tasks[0]}</small>
            </div>
          ))}
        </div>
        {plan.risks.length > 0 && (
          <div className="sd-risk">
            <Icon name="alert" size={14} /> {plan.risks[0]}
          </div>
        )}
      </div>
    );
  }

  return <pre className="json-pre">{JSON.stringify(d, null, 2)}</pre>;
}