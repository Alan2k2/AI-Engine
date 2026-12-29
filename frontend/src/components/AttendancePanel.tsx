import { CalendarCheck2 } from "lucide-react";
import type { AttendanceAnalysis } from "../types";

interface Props {
  data: AttendanceAnalysis;
}

export function AttendancePanel({ data }: Props) {
  const items = [
    { label: "Total Working Days", value: data.total_working_days, sub: `${data.period_start} → ${data.period_end}` },
    { label: "Present Days", value: data.present_days, sub: `Streak: ${data.current_present_streak} days` },
    { label: "Absent Days", value: data.absent_days, sub: "Unplanned absences" },
    { label: "Half Days", value: data.half_days, sub: "Partial shifts" },
    { label: "Leave Days", value: data.leave_days, sub: "Approved leaves" },
    { label: "Late Login Count", value: data.late_login_count, sub: `Punctuality: ${data.punctuality_score}/100` },
    { label: "Early Logout Count", value: data.early_logout_count, sub: "Before shift end" },
    { label: "Total Working Hours", value: `${data.total_working_hours}h`, sub: `Overtime: ${data.overtime_hours}h` },
    { label: "Avg Daily Hours", value: `${data.average_daily_working_hours}h`, sub: `Attendance: ${data.attendance_rate_pct}%` },
  ];

  const rateClass =
    data.attendance_rate_pct >= 88 ? "good" : data.attendance_rate_pct >= 75 ? "warn" : "bad";

  return (
    <section className="panel">
      <div className="panel-header">
        <div className="panel-title">
          <CalendarCheck2 size={18} color="#22d3ee" />
          <span>Attendance Analysis</span>
        </div>
        <span className={`badge ${rateClass}`}>
          Attendance Rate: {data.attendance_rate_pct}% • Punctuality {data.punctuality_score}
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
    </section>
  );
}
