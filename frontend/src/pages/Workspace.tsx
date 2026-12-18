import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useState } from "react";
import { Icon } from "../components/Icons";
import { api } from "../lib/api";
import { useAsync, useFlash } from "../lib/hooks";

const NAV = [
  { to: "/app", label: "总览", icon: "grid", end: true },
  { to: "/app/resumes", label: "简历中心", icon: "doc" },
  { to: "/app/jobs", label: "岗位匹配", icon: "target" },
  { to: "/app/applications", label: "投递看板", icon: "kanban" },
  { to: "/app/interviews", label: "面试教练", icon: "mic" },
  { to: "/app/runs", label: "智能体轨迹", icon: "layers" },
];

export function Workspace() {
  const { data: health } = useAsync(api.health, []);
  const [loadingDemo, setLoadingDemo] = useState(false);
  const [flash, setFlash] = useFlash();
  const navigate = useNavigate();

  const loadDemo = async () => {
    setLoadingDemo(true);
    try {
      const res = await api.loadDemo();
      setFlash(res.message);
      if (res.loaded) {
        navigate("/app");
        window.setTimeout(() => window.location.reload(), 100);
      }
    } catch (e: any) {
      setFlash(e.message || "示例数据载入失败");
    } finally {
      setLoadingDemo(false);
    }
  };

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <NavLink to="/" className="side-brand" aria-label="返回首页">
          <span className="brand-mark">
            <Icon name="spark" size={15} />
          </span>
          <span>
            OfferPilot<small>工作台</small>
          </span>
        </NavLink>
        <nav className="side-nav" aria-label="工作台导航">
          {NAV.map((item) => (
            <NavLink key={item.to} to={item.to} end={item.end} className={({ isActive }) => `side-link ${isActive ? "is-active" : ""}`}>
              <Icon name={item.icon} size={18} />
              <span>{item.label}</span>
            </NavLink>
          ))}
        </nav>
        <div className="side-foot">
          <div className="engine-card">
            <span className={`dot ${health?.llm_mode === "llm" ? "dot-violet" : "dot-green"}`} />
            <div>
              <strong>{health?.llm_mode === "llm" ? "大模型模式" : "本地推理引擎"}</strong>
              <small>{health?.llm_mode === "llm" ? health.llm_model || "OpenAI 兼容接口" : "零配置 · 结果可复现"}</small>
            </div>
          </div>
          <button className="side-demo" onClick={loadDemo} disabled={loadingDemo}>
            <Icon name="refresh" size={15} /> {loadingDemo ? "载入中…" : "载入示例数据"}
          </button>
          <a className="side-github" href="https://github.com/idellroberrtson-dot/offerpilot" target="_blank" rel="noreferrer">
            <Icon name="link" size={14} /> 源码仓库
          </a>
        </div>
      </aside>

      <main className="app-main">
        <Outlet />
      </main>

      {flash && <div className="toast">{flash}</div>}
    </div>
  );
}