import { TrendingUp, TrendingDown, Minus, Activity } from "lucide-react";
import type { ProductivityAnalysis } from "../types";

interface Props {
  data: ProductivityAnalysis;
}

export function ProductivityPanel({ data }: Props) {
  const trendBadge =
    data.trend_direction === "improving"
      ? { cls: "good", icon: <TrendingUp size={13} />, label: `+${data.daily_productivity_change} pts Improving` }
      : data.trend_direction === "declining"
      ? { cls: "bad", icon: <TrendingDown size={13} />, label: `${data.daily_productivity_change} pts Declining` }
      : { cls: "neutral", icon: <Minus size={13} />, label: `${data.daily_productivity_change} pts Stable` };

  const items = [
    { label: "Avg Daily Productivity", value: `${data.average_daily_productivity}`, sub: "Out of 100" },
    { label: "Monthly Prod. Score", value: `${data.monthly_productivity_score}`, sub: "Weighted composite" },
    { label: "Tasks Completed", value: data.total_tasks_completed, sub: "Delivered in period" },
    { label: "Pending Tasks", value: data.pending_tasks, sub: `Focus Index: ${data.focus_index}` },
    { label: "Overdue Tasks", value: data.overdue_tasks, sub: `Capacity: ${data.workload_capacity_pct}%` },
    { label: "Task Quality", value: `${data.task_quality}%`, sub: "QA / Review average" },
    { label: "Time Efficiency", value: `${data.time_efficiency}%`, sub: "Est. vs actual hours" },
    { label: "Deadline Performance", value: `${data.deadline_performance}%`, sub: "On-time delivery rate" },
    {
      label: "Daily Change",
      value: `${data.daily_productivity_change >= 0 ? "+" : ""}${data.daily_productivity_change}`,
      sub: data.trend_direction,
    },
  ];

  const series = data.daily_series.slice(-14);

  return (
    <section className="panel">
      <div className="panel-header">
        <div className="panel-title">
          <Activity size={18} color="#818cf8" />
          <span>Productivity Analysis</span>
        </div>
        <span className={`badge ${trendBadge.cls}`}>
          {trendBadge.icon}
          {trendBadge.label}
        </span>
      </div>

      <div className="metric-grid">
        {items.map((m) => (
          <div className="metric-card" key={m.label}>
            <div className="metric-label">{m.label}</div>
            <div className="metric-value">{m.value}</div>
            <div className="metric-sub">{m.sub}</div>
          </div>
        ))}
      </div>

      {series.length > 0 && (
        <div className="sparkline-box">
          <div className="metric-label" style={{ marginBottom: 8 }}>
            Daily Productivity Trend (Last {series.length} Working Days)
          </div>
          <div style={{ display: "flex", alignItems: "flex-end", gap: 6, height: 84 }}>
            {series.map((pt) => {
              const h = Math.max(8, Math.round((pt.score / 100) * 76));
              const color =
                pt.score === 0
                  ? "#334155"
                  : pt.score >= 80
                  ? "#10b981"
                  : pt.score >= 60
                  ? "#6366f1"
                  : "#f59e0b";
              return (
                <div
                  key={pt.date}
                  title={`${pt.date}: Score ${pt.score} (${pt.worked_hours}h, ${pt.tasks_completed} tasks)`}
                  style={{
                    flex: 1,
                    display: "flex",
                    flexDirection: "column",
                    alignItems: "center",
                    gap: 4,
                  }}
                >
                  <div
                    style={{
                      width: "100%",
                      height: `${h}px`,
                      background: color,
                      borderRadius: "6px 6px 2px 2px",
                      opacity: 0.9,
                    }}
                  />
                  <span style={{ fontSize: 10, color: "#94a3b8" }}>{pt.date.slice(5)}</span>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </section>
  );
}
