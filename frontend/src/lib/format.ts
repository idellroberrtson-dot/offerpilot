export const STAGES = [
  { key: "wishlist", label: "想投递", tone: "slate" },
  { key: "applied", label: "已投递", tone: "blue" },
  { key: "assessment", label: "笔试 / 测评", tone: "violet" },
  { key: "interview", label: "面试中", tone: "orange" },
  { key: "offer", label: "已获 Offer", tone: "green" },
  { key: "rejected", label: "已结束", tone: "gray" },
];

export const stageLabel = (key: string) => STAGES.find((s) => s.key === key)?.label ?? key;

export const KIND_LABEL: Record<string, string> = {
  resume_audit: "简历诊断",
  job_match: "岗位匹配",
  full_review: "全流程评审",
};

export const STATUS_LABEL: Record<string, string> = {
  queued: "排队中",
  running: "运行中",
  completed: "已完成",
  failed: "失败",
  pending: "等待中",
};

export const SEVERITY_LABEL: Record<string, string> = { high: "高优先级", medium: "中优先级", low: "低优先级" };

export const PRIORITY_LABEL: Record<string, string> = { high: "高", medium: "中", low: "低" };

export function formatDateTime(value: string | null | undefined): string {
  if (!value) return "—";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return "—";
  const mm = `${d.getMonth() + 1}`.padStart(2, "0");
  const dd = `${d.getDate()}`.padStart(2, "0");
  const hh = `${d.getHours()}`.padStart(2, "0");
  const mi = `${d.getMinutes()}`.padStart(2, "0");
  return `${d.getFullYear()}-${mm}-${dd} ${hh}:${mi}`;
}

export function formatShortDate(value: string | null | undefined): string {
  if (!value) return "—";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return "—";
  return `${d.getMonth() + 1} 月 ${d.getDate()} 日`;
}

export function relativeTime(value: string | null | undefined): string {
  if (!value) return "—";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return "—";
  const diff = Date.now() - d.getTime();
  const minutes = Math.round(diff / 60000);
  if (minutes < 1) return "刚刚";
  if (minutes < 60) return `${minutes} 分钟前`;
  const hours = Math.round(minutes / 60);
  if (hours < 24) return `${hours} 小时前`;
  const days = Math.round(hours / 24);
  if (days < 30) return `${days} 天前`;
  return formatShortDate(value);
}

export function formatDuration(ms: number | null | undefined): string {
  if (ms === null || ms === undefined) return "—";
  if (ms < 1000) return `${ms} ms`;
  if (ms < 60000) return `${(ms / 1000).toFixed(1)} 秒`;
  return `${Math.floor(ms / 60000)} 分 ${Math.round((ms % 60000) / 1000)} 秒`;
}

export function daysLabel(days: number): string {
  if (days < 0) return `已逾期 ${Math.abs(days)} 天`;
  if (days === 0) return "今天";
  if (days === 1) return "明天";
  return `${days} 天后`;
}

export function scoreTone(score: number | null | undefined): "excellent" | "good" | "stretch" | "low" {
  if (score === null || score === undefined) return "low";
  if (score >= 85) return "excellent";
  if (score >= 70) return "good";
  if (score >= 55) return "stretch";
  return "low";
}

export function toLocalInputValue(date: Date): string {
  const pad = (n: number) => `${n}`.padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
}