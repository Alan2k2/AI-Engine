import { useState } from "react";
import { KeyRound, X, Check, Send } from "lucide-react";
import { api } from "../api/client";
import type { CreateSessionResponse, EmployeeOverview } from "../types";

interface Props {
  onClose: () => void;
  employeeId?: string;
  onDataAnalyzed: (overview: EmployeeOverview) => void;
}

const SAMPLE_PMS_PAYLOAD = `{
  "employee": {
    "id": "pms_emp_42",
    "external_pms_id": "PMS-42",
    "full_name": "Kiran Rao",
    "email": "kiran@company.com",
    "department": "Engineering",
    "role": "employee",
    "daily_capacity_hours": 8.0
  },
  "attendance_logs": [
    {
      "employee_id": "pms_emp_42",
      "work_date": "2026-12-26",
      "status": "present",
      "worked_hours": 8.5,
      "is_late_login": false,
      "late_minutes": 0,
      "is_early_logout": false,
      "early_logout_minutes": 0
    },
    {
      "employee_id": "pms_emp_42",
      "work_date": "2026-12-28",
      "status": "present",
      "worked_hours": 9.2,
      "is_late_login": true,
      "late_minutes": 20,
      "is_early_logout": false,
      "early_logout_minutes": 0
    }
  ],
  "tasks": [
    {
      "id": "pms_task_101",
      "employee_id": "pms_emp_42",
      "title": "Payment Webhook Handler",
      "priority": "high",
      "status": "completed",
      "estimated_hours": 5.0,
      "actual_hours": 4.5,
      "quality_score": 93.0,
      "due_date": "2026-12-28T18:00:00",
      "completed_at": "2026-12-28T16:30:00"
    },
    {
      "id": "pms_task_102",
      "employee_id": "pms_emp_42",
      "title": "Sprint API Migration",
      "priority": "high",
      "status": "overdue",
      "estimated_hours": 4.0,
      "actual_hours": 2.0,
      "due_date": "2026-12-27T18:00:00"
    }
  ]
}`;

export function PmsIntegrationModal({ onClose, employeeId, onDataAnalyzed }: Props) {
  const [apiKey, setApiKey] = useState("pms_dev_secret_key_change_me");
  const [clientName, setClientName] = useState("My-PMS-System");
  const [scope, setScope] = useState("pms_service");
  const [session, setSession] = useState<CreateSessionResponse | null>(null);
  const [payloadText, setPayloadText] = useState(SAMPLE_PMS_PAYLOAD);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);

  const handleGenerate = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.createSession({
        api_key: apiKey,
        pms_client_name: clientName,
        employee_id: employeeId,
        scope,
      });
      setSession(res);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to create Redis API session");
    } finally {
      setLoading(false);
    }
  };

  const handlePushPayload = async () => {
    if (!session) {
      setError("Generate a Redis session token first (Step 1).");
      return;
    }
    setAnalyzing(true);
    setError(null);
    try {
      const parsed = JSON.parse(payloadText);
      const res = await api.analyzePmsPayload(session.session_token, parsed);
      onDataAnalyzed(res.overview);
      onClose();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to analyze PMS payload");
    } finally {
      setAnalyzing(false);
    }
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-card" style={{ maxWidth: 700, maxHeight: "90vh", overflowY: "auto" }} onClick={(e) => e.stopPropagation()}>
        <div className="panel-header" style={{ marginBottom: 0 }}>
          <div className="panel-title">
            <KeyRound size={18} color="#22d3ee" />
            <span>PMS → AI Engine Session &amp; Data Share</span>
          </div>
          <button className="btn" onClick={onClose}>
            <X size={15} />
          </button>
        </div>

        <p style={{ fontSize: 13, color: "#94a3b8" }}>
          <strong>Step 1:</strong> Your Project Management System requests a Redis-backed session token via <code>POST /api/sessions</code>.<br />
          <strong>Step 2:</strong> Your PMS pushes employee attendance &amp; tasks to <code>POST /api/pms/analyze</code> (or batch <code>POST /api/pms/ingest</code>), and the Rust AI Engine analyzes it immediately.
        </p>

        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10 }}>
          <div>
            <div className="metric-label" style={{ marginBottom: 4 }}>PMS API Key</div>
            <input
              className="select-control"
              style={{ width: "100%" }}
              value={apiKey}
              onChange={(e) => setApiKey(e.target.value)}
            />
          </div>
          <div>
            <div className="metric-label" style={{ marginBottom: 4 }}>PMS Client Name</div>
            <input
              className="select-control"
              style={{ width: "100%" }}
              value={clientName}
              onChange={(e) => setClientName(e.target.value)}
            />
          </div>
        </div>

        <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
          <select className="select-control" value={scope} onChange={(e) => setScope(e.target.value)}>
            <option value="pms_service">Scope: pms_service</option>
            <option value="admin">Scope: admin</option>
            <option value="manager">Scope: manager</option>
            <option value="employee">Scope: employee</option>
          </select>
          <button className="btn btn-primary" onClick={handleGenerate} disabled={loading}>
            {loading ? "Issuing..." : "1. Create Redis Session Token"}
          </button>
        </div>

        {error && <div className="badge bad">{error}</div>}

        {session && (
          <div className="alert-item info">
            <div style={{ fontWeight: 600, display: "flex", alignItems: "center", gap: 6 }}>
              <Check size={14} /> Session Active in Redis (TTL {session.ttl_seconds}s)
            </div>
            <div style={{ fontSize: 12, marginTop: 4, wordBreak: "break-all" }}>
              Authorization: <code>Bearer {session.session_token}</code>
            </div>
          </div>
        )}

        <div>
          <div className="metric-label" style={{ marginBottom: 6 }}>
            2. Share PMS JSON Payload to <code>POST /api/pms/analyze</code>
          </div>
          <textarea
            value={payloadText}
            onChange={(e) => setPayloadText(e.target.value)}
            rows={12}
            style={{
              width: "100%",
              background: "#070b16",
              color: "#cbd5e1",
              border: "1px solid var(--border)",
              borderRadius: 10,
              padding: 10,
              fontFamily: "ui-monospace, Consolas, monospace",
              fontSize: 12,
            }}
          />
          <div style={{ marginTop: 8, display: "flex", justifyContent: "flex-end" }}>
            <button
              className="btn btn-primary"
              onClick={handlePushPayload}
              disabled={analyzing || !session}
            >
              <Send size={14} />
              {analyzing ? "Analyzing..." : "Push PMS Data & Run Rust Neural Analysis"}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
