export interface Health {
  status: string;
  app: string;
  version: string;
  llm_mode: "local" | "llm";
  llm_model: string | null;
}

export interface AuditDimension {
  key: string;
  label: string;
  score: number;
  max: number;
  comment: string;
}

export interface AuditIssue {
  id: string;
  severity: "high" | "medium" | "low";
  title: string;
  detail: string;
  fix: string;
}

export interface Audit {
  score: number;
  grade: string;
  grade_code: string;
  dimensions: AuditDimension[];
  issues: AuditIssue[];
  strengths: string[];
  stats: {
    chars: number;
    lines: number;
    bullet_count: number;
    quantified_bullets: number;
    quantified_ratio: number;
    strong_verb_bullets: number;
    strong_verb_ratio: number;
    skill_count: number;
  };
  summary: string;
}

export interface ResumeSkill {
  name: string;
  category: string;
  hits: number;
  evidence: string[];
}

export interface ResumeParsed {
  contact?: { email: string | null; phone: string | null; links: string[] };
  sections?: Record<string, string>;
  section_keys?: string[];
  skills?: ResumeSkill[];
  bullets?: { text: string; section: string }[];
  stats?: Audit["stats"];
  audit?: Audit;
  category_coverage?: { category: string; count: number; skills: string[] }[];
}

export interface Resume {
  id: number;
  title: string;
  file_name: string | null;
  content: string;
  parsed: ResumeParsed;
  ats_score: number | null;
  created_at: string;
  updated_at: string;
}

export interface JobSkill {
  name: string;
  category: string;
  required: boolean;
  bonus: boolean;
  hits: number;
}

export interface LastMatch {
  resume_id: number | null;
  resume_title: string | null;
  score: number;
  verdict: string;
  tone: string;
  summary?: string;
  coverage?: number;
  dimensions?: MatchDimension[];
  matched?: { skill: string; category: string; status: string; evidence: string | null }[];
  gaps?: { skill: string; importance: string; category: string; advice: string }[];
  matched_required: string[];
  missing_required: string[];
  matched_bonus?: string[];
  missing_bonus?: string[];
}

export interface JobParsed {
  skills?: JobSkill[];
  required?: string[];
  bonus?: string[];
  keywords?: string[];
  seniority?: string;
  tracks?: string[];
  last_match?: LastMatch;
}

export interface Job {
  id: number;
  company: string;
  title: string;
  location: string | null;
  salary: string | null;
  source_url: string | null;
  description: string;
  parsed: JobParsed;
  created_at: string;
}

export interface Application {
  id: number;
  job_id: number;
  resume_id: number | null;
  stage: string;
  priority: "high" | "medium" | "low";
  next_action: string | null;
  next_action_at: string | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
  job: {
    id: number;
    company: string;
    title: string;
    location: string | null;
    salary: string | null;
    match: LastMatch | null;
  } | null;
}

export interface Question {
  id: number;
  job_id: number;
  resume_id: number | null;
  run_id: number | null;
  category: string;
  question: string;
  hint: string;
  evidence: string | null;
  difficulty: string;
  mastered: boolean;
  created_at: string;
}

export interface MatchDimension {
  key: string;
  label: string;
  score: number;
  max: number;
  comment: string;
}

export interface MatchResult {
  score: number;
  verdict: string;
  tone: string;
  summary: string;
  dimensions: MatchDimension[];
  matched: { skill: string; category: string; status: string; evidence: string | null }[];
  gaps: { skill: string; importance: string; category: string; advice: string }[];
  missing_required: string[];
  missing_bonus: string[];
  matched_required: string[];
  matched_bonus: string[];
  suggested_keywords: string[];
  coverage: number;
  track_overlap: string[];
}

export interface TailorResult {
  headline: string;
  summary_rewrite: string;
  keyword_additions: { keyword: string; where: string; reason: string }[];
  bullet_rewrites: { original: string; rewritten: string; why: string; target_keyword: string; metric_hint: string }[];
  section_order: string[];
  dos: string[];
  donts: string[];
  summary: string;
  llm_used?: boolean;
}

export interface InterviewQuestionDraft {
  category: string;
  question: string;
  hint: string;
  evidence: string | null;
  difficulty: string;
}

export interface ActionPlan {
  readiness_score: number;
  verdict: string;
  priorities: { title: string; action: string; impact: string; time: string; source: string }[];
  plan: { day: number; focus: string; tasks: string[] }[];
  risks: string[];
  summary: string;
}

export interface RunSummaryScores {
  ats_score?: number | null;
  match_score?: number | null;
  readiness_score?: number | null;
  verdict?: string | null;
}

export interface AgentStep {
  id: number;
  run_id: number;
  position: number;
  agent_key: string;
  agent_name: string;
  title: string;
  status: "pending" | "running" | "completed" | "failed";
  summary: string;
  detail: Record<string, any>;
  tokens: number;
  duration_ms: number;
}

export interface AgentRun {
  id: number;
  kind: string;
  title: string;
  status: "queued" | "running" | "completed" | "failed";
  resume_id: number | null;
  job_id: number | null;
  engine: "local" | "llm";
  total_tokens: number;
  duration_ms: number;
  error: string | null;
  output: {
    agents?: Record<string, any>;
    summary?: RunSummaryScores;
    engine?: string;
  };
  created_at: string;
  finished_at: string | null;
  steps?: AgentStep[];
}

export interface CatalogAgent {
  key: string;
  name: string;
  role: string;
  description: string;
  icon: string;
}

export interface DashboardData {
  stats: {
    resume_count: number;
    job_count: number;
    application_count: number;
    active_application_count: number;
    interviewing_count: number;
    offer_count: number;
    avg_ats: number | null;
    question_count: number;
    mastered_count: number;
    llm_tokens: number;
  };
  stages: { key: string; label: string; count: number }[];
  funnel: { key: string; label: string; count: number }[];
  recent_runs: AgentRun[];
  upcoming: {
    id: number;
    job_id: number;
    company: string;
    title: string;
    stage: string;
    next_action: string;
    next_action_at: string;
    days_left: number;
  }[];
  category_coverage: { category: string; count: number }[];
  latest_matches: { job_id: number; company: string; title: string; score: number | null; verdict?: string; tone?: string; resume_id?: number | null; resume_title?: string | null }[];
  skill_count: number;
}