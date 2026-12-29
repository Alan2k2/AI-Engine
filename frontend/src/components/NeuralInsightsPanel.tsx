import { BrainCircuit, ShieldAlert, Users } from "lucide-react";
import type { NeuralInsights, TeamAnalytics } from "../types";

interface Props {
  neural: NeuralInsights;
  team: TeamAnalytics | null;
  onSelectEmployee: (id: string) => void;
}

export function NeuralInsightsPanel({ neural, team, onSelectEmployee }: Props) {
  const burnoutBadge =
    neural.burnout_risk_pct >= 70
      ? "bad"
      : neural.burnout_risk_pct >= 45
      ? "warn"
      : "good";

  return (
    <div className="two-col">
      <section className="panel">
        <div className="panel-header">
          <div className="panel-title">
            <BrainCircuit size={18} color="#c084fc" />
            <span>Pure-Rust Neural Predictions</span>
          </div>
          <span className={`badge ${burnoutBadge}`}>
            Burnout: {neural.burnout_risk_pct}% ({neural.burnout_level})
          </span>
        </div>

        <div className="metric-grid" style={{ gridTemplateColumns: "repeat(2, 1fr)" }}>
          <div className="metric-card">
            <div className="metric-label">7-Day Forecast</div>
            <div className="metric-value">{neural.forecast_7d_productivity}</div>
            <div className="metric-sub">Predicted productivity</div>
          </div>
          <div className="metric-card">
            <div className="metric-label">30-Day Forecast</div>
            <div className="metric-value">{neural.forecast_30d_productivity}</div>
            <div className="metric-sub">Predicted monthly score</div>
          </div>
          <div className="metric-card">
            <div className="metric-label">Deadline Hit Prob</div>
            <div className="metric-value">{neural.deadline_hit_probability_pct}%</div>
            <div className="metric-sub">Next task est: {neural.estimated_next_task_hours}h</div>
          </div>
          <div className="metric-card">
            <div className="metric-label">Autoencoder Anomaly</div>
            <div className="metric-value">{neural.anomaly_score}</div>
            <div className="metric-sub">
              {neural.anomaly_detected ? "Anomaly Flagged" : "Normal Pattern"}
            </div>
          </div>
        </div>

        <div className="alert-list">
          {neural.alerts.map((a, idx) => (
            <div key={idx} className={`alert-item ${a.severity}`}>
              <div style={{ fontWeight: 600, display: "flex", alignItems: "center", gap: 6 }}>
                <ShieldAlert size={14} />
                {a.title}
              </div>
              <div style={{ color: "#94a3b8", marginTop: 3, fontSize: 12 }}>
                {a.recommendation}
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="panel">
        <div className="panel-header">
          <div className="panel-title">
            <Users size={18} color="#38bdf8" />
            <span>Team Benchmarks</span>
          </div>
          {team && (
            <span className="badge neutral">
              Avg Prod: {team.avg_productivity_score} • Overdue: {team.total_overdue_tasks}
            </span>
          )}
        </div>

        {team && team.members.length > 0 ? (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Employee</th>
                  <th>Prod</th>
                  <th>Att%</th>
                  <th>Burnout</th>
                  <th>Overdue</th>
                </tr>
              </thead>
              <tbody>
                {team.members.map((m) => (
                  <tr
                    key={m.employee_id}
                    onClick={() => onSelectEmployee(m.employee_id)}
                    style={{ cursor: "pointer" }}
                  >
                    <td>
                      <div style={{ fontWeight: 600 }}>{m.full_name}</div>
                      <div style={{ fontSize: 11, color: "#94a3b8" }}>{m.department}</div>
                    </td>
                    <td>{m.monthly_productivity_score}</td>
                    <td>{m.attendance_rate_pct}%</td>
                    <td>
                      <span
                        className={`badge ${
                          m.burnout_risk_pct >= 65
                            ? "bad"
                            : m.burnout_risk_pct >= 40
                            ? "warn"
                            : "good"
                        }`}
                      >
                        {m.burnout_risk_pct}%
                      </span>
                    </td>
                    <td>{m.overdue_tasks}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p style={{ fontSize: 13, color: "#94a3b8" }}>No team members loaded yet.</p>
        )}

        <div style={{ marginTop: 14, fontSize: 11, color: "#94a3b8" }}>
          <div><strong>Active Rust Neural Architectures:</strong></div>
          <div>• BurnoutNet: {neural.model_versions.burnout_net}</div>
          <div>• ForecastNet: {neural.model_versions.forecast_net}</div>
          <div>• AnomalyAE: {neural.model_versions.anomaly_autoencoder}</div>
          <div>• IntentNet: {neural.model_versions.intent_net}</div>
        </div>
      </section>
    </div>
  );
}
