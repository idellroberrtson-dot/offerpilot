import { useId } from "react";

const TONES: Record<string, [string, string]> = {
  excellent: ["#30d158", "#64d2ff"],
  good: ["#0a84ff", "#64d2ff"],
  stretch: ["#ff9f0a", "#ffd60a"],
  low: ["#ff453a", "#ff9f0a"],
  neutral: ["#8e8e93", "#c7c7cc"],
  violet: ["#bf5af2", "#5e5ce6"],
};

export function Ring({
  value,
  size = 120,
  stroke = 9,
  tone = "good",
  label,
  suffix,
  animate = true,
}: {
  value: number;
  size?: number;
  stroke?: number;
  tone?: keyof typeof TONES | string;
  label?: string;
  suffix?: string;
  animate?: boolean;
}) {
  const gid = useId().replace(/:/g, "");
  const [from, to] = TONES[tone] ?? TONES.good;
  const clamped = Math.max(0, Math.min(100, value));
  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference * (1 - clamped / 100);

  return (
    <div className="ring" style={{ width: size, height: size }}>
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
        <defs>
          <linearGradient id={`ring-${gid}`} x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor={from} />
            <stop offset="100%" stopColor={to} />
          </linearGradient>
        </defs>
        <circle cx={size / 2} cy={size / 2} r={radius} fill="none" stroke="rgba(120,120,128,0.16)" strokeWidth={stroke} />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={`url(#ring-${gid})`}
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          transform={`rotate(-90 ${size / 2} ${size / 2})`}
          style={animate ? { transition: "stroke-dashoffset 900ms cubic-bezier(0.22,1,0.36,1)" } : undefined}
        />
      </svg>
      <div className="ring-center">
        <span className="ring-value" style={{ fontSize: size * 0.28 }}>
          {Math.round(value)}
          {suffix && <small>{suffix}</small>}
        </span>
        {label && <span className="ring-label">{label}</span>}
      </div>
    </div>
  );
}

export function Bar({ value, max, tone = "blue", delay = 0 }: { value: number; max: number; tone?: string; delay?: number }) {
  const pct = max > 0 ? Math.max(0, Math.min(100, (value / max) * 100)) : 0;
  return (
    <div className="bar-track">
      <div className={`bar-fill tone-${tone}`} style={{ width: `${pct}%`, transitionDelay: `${delay}ms` }} />
    </div>
  );
}

export function Radar({ data, size = 260 }: { data: { category: string; count: number }[]; size?: number }) {
  const n = Math.max(3, data.length);
  const center = size / 2;
  const radius = size * 0.34;
  const max = Math.max(1, ...data.map((d) => d.count));
  const angle = (i: number) => (Math.PI * 2 * i) / n - Math.PI / 2;
  const point = (i: number, r: number) => [center + Math.cos(angle(i)) * r, center + Math.sin(angle(i)) * r];
  const polygon = (r: number) => data.map((_, i) => point(i, r).join(",")).join(" ");
  const valuePoints = data.map((d, i) => point(i, (d.count / max) * radius).join(",")).join(" ");

  return (
    <svg className="radar" width={size} height={size} viewBox={`0 0 ${size} ${size}`} role="img" aria-label="技能覆盖雷达图">
      {[0.25, 0.5, 0.75, 1].map((k) => (
        <polygon key={k} points={polygon(radius * k)} fill="none" stroke="rgba(60,60,67,0.12)" strokeWidth="1" />
      ))}
      {data.map((_, i) => (
        <line key={i} x1={center} y1={center} x2={point(i, radius)[0]} y2={point(i, radius)[1]} stroke="rgba(60,60,67,0.1)" strokeWidth="1" />
      ))}
      <polygon points={valuePoints} fill="rgba(0,113,227,0.16)" stroke="#0071e3" strokeWidth="2" strokeLinejoin="round" />
      {data.map((d, i) => {
        const [x, y] = point(i, (d.count / max) * radius);
        return <circle key={d.category} cx={x} cy={y} r="4" fill="#fff" stroke="#0071e3" strokeWidth="2" />;
      })}
      {data.map((d, i) => {
        const [x, y] = point(i, radius + 24);
        return (
          <text key={d.category} x={x} y={y} textAnchor="middle" dominantBaseline="middle" className="radar-label">
            {d.category}
            <tspan x={x} dy="14" className="radar-count">
              {d.count}
            </tspan>
          </text>
        );
      })}
    </svg>
  );
}