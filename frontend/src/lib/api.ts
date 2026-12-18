import type {
  ActionPlan,
  AgentRun,
  Application,
  Audit,
  CatalogAgent,
  DashboardData,
  Health,
  Job,
  MatchResult,
  Question,
  Resume,
  RunSummaryScores,
  TailorResult,
} from "./types";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const isForm = init?.body instanceof FormData;
  const res = await fetch(path, {
    ...init,
    headers: {
      ...(isForm ? {} : { "Content-Type": "application/json" }),
      ...(init?.headers || {}),
    },
  });
  if (!res.ok) {
    let detail = res.statusText || "请求失败";
    try {
      const data = await res.json();
      if (typeof data?.detail === "string") detail = data.detail;
      else if (Array.isArray(data?.detail)) detail = data.detail.map((d: any) => d.msg).join("；");
    } catch {
      /* ignore */
    }
    throw new ApiError(detail, res.status);
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export const api = {
  health: () => req<Health>("/api/health"),
  dashboard: () => req<DashboardData>("/api/dashboard"),
  catalog: () => req<{ agents: CatalogAgent[]; kinds: { key: string; label: string; description: string; agents: string[]; needs_job: boolean }[] }>("/api/agents/catalog"),

  resumes: () => req<Resume[]>("/api/resumes"),
  resume: (id: number) => req<Resume>(`/api/resumes/${id}`),
  createResume: (body: { title: string; content: string }) =>
    req<Resume>("/api/resumes", { method: "POST", body: JSON.stringify(body) }),
  uploadResume: (file: File, title?: string) => {
    const form = new FormData();
    form.append("file", file);
    if (title) form.append("title", title);
    return req<Resume>("/api/resumes/upload", { method: "POST", body: form });
  },
  deleteResume: (id: number) => req<void>(`/api/resumes/${id}`, { method: "DELETE" }),

  jobs: () => req<Job[]>("/api/jobs"),
  job: (id: number) => req<Job>(`/api/jobs/${id}`),
  createJob: (body: { company: string; title: string; description: string; location?: string; salary?: string; source_url?: string }) =>
    req<Job>("/api/jobs", { method: "POST", body: JSON.stringify(body) }),
  deleteJob: (id: number) => req<void>(`/api/jobs/${id}`, { method: "DELETE" }),

  applications: () => req<Application[]>("/api/applications"),
  createApplication: (body: Partial<Application> & { job_id: number }) =>
    req<Application>("/api/applications", { method: "POST", body: JSON.stringify(body) }),
  updateApplication: (id: number, body: Partial<Application>) =>
    req<Application>(`/api/applications/${id}`, { method: "PATCH", body: JSON.stringify(body) }),
  deleteApplication: (id: number) => req<void>(`/api/applications/${id}`, { method: "DELETE" }),

  questions: (params: { job_id?: number; resume_id?: number } = {}) => {
    const qs = new URLSearchParams();
    if (params.job_id) qs.set("job_id", String(params.job_id));
    if (params.resume_id) qs.set("resume_id", String(params.resume_id));
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return req<Question[]>(`/api/questions${suffix}`);
  },
  updateQuestion: (id: number, mastered: boolean) =>
    req<Question>(`/api/questions/${id}`, { method: "PATCH", body: JSON.stringify({ mastered }) }),

  runs: (limit = 30) => req<AgentRun[]>(`/api/agents/runs?limit=${limit}`),
  run: (id: number) => req<AgentRun>(`/api/agents/runs/${id}`),
  startRun: (body: { kind: string; resume_id?: number | null; job_id?: number | null }) =>
    req<AgentRun>("/api/agents/runs", { method: "POST", body: JSON.stringify(body) }),

  loadDemo: () => req<{ loaded: boolean; message: string }>("/api/demo/load", { method: "POST" }),
};

export type RunEvent =
  | { type: "snapshot"; run: AgentRun }
  | { type: "run.updated"; run: AgentRun }
  | { type: "step.updated"; step: AgentRun["steps"] extends (infer S)[] | undefined ? S : never }
  | { type: "run.finished"; run: AgentRun };

export function openRunStream(runId: number, onEvent: (event: RunEvent) => void): () => void {
  let closed = false;
  const es = new EventSource(`/api/agents/runs/${runId}/events`);
  const close = () => {
    if (closed) return;
    closed = true;
    es.close();
  };
  const handle = (type: string) => (raw: MessageEvent) => {
    if (closed) return;
    try {
      const data = JSON.parse(raw.data);
      onEvent({ type, ...data } as RunEvent);
      if (type === "run.finished" || (type === "snapshot" && data?.run && ["completed", "failed"].includes(data.run.status))) {
        close();
      }
    } catch {
      /* ignore malformed event */
    }
  };
  ["snapshot", "run.updated", "step.updated", "run.finished"].forEach((t) => es.addEventListener(t, handle(t) as EventListener));
  es.onerror = () => {
    /* browser retries automatically; the hook also polls the run detail as a fallback */
  };
  return close;
}

// Agent output accessors keep page code type-safe without importing backend models.
export function getAudit(run: AgentRun): Audit | null {
  return run.output?.agents?.resume_analyst?.audit ?? null;
}
export function getMatch(run: AgentRun): MatchResult | null {
  return run.output?.agents?.job_matcher?.match ?? null;
}
export function getTailor(run: AgentRun): TailorResult | null {
  return run.output?.agents?.resume_tailor ?? null;
}
export function getPlan(run: AgentRun): ActionPlan | null {
  return run.output?.agents?.action_planner ?? null;
}
export function getSummary(run: AgentRun): RunSummaryScores {
  return run.output?.summary ?? {};
}