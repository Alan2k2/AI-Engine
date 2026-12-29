import { useEffect, useState } from "react";
import { Cpu, KeyRound, RefreshCw, Server, UploadCloud } from "lucide-react";
import { api } from "./api/client";
import { AttendancePanel } from "./components/AttendancePanel";
import { ProductivityPanel } from "./components/ProductivityPanel";
import { NeuralInsightsPanel } from "./components/NeuralInsightsPanel";
import { ChatSidebar } from "./components/ChatSidebar";
import { PmsIntegrationModal } from "./components/PmsIntegrationModal";
import type { Employee, EmployeeOverview, TeamAnalytics } from "./types";

export default function App() {
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [selectedId, setSelectedId] = useState<string>("");
  const [overview, setOverview] = useState<EmployeeOverview | null>(null);
  const [team, setTeam] = useState<TeamAnalytics | null>(null);
  const [apiConnected, setApiConnected] = useState<boolean>(false);
  const [training, setTraining] = useState<boolean>(false);
  const [showPmsModal, setShowPmsModal] = useState<boolean>(false);

  const loadEmployeeData = async (empId: string) => {
    try {
      const [ov, tm] = await Promise.all([api.getOverview(empId), api.getTeam()]);
      setOverview(ov);
      setTeam(tm);
      setApiConnected(true);
    } catch {
      setApiConnected(false);
    }
  };

  const refreshFromBackend = async (preferredEmployeeId?: string) => {
    try {
      await api.health();
      setApiConnected(true);
      const emps = await api.listEmployees();
      setEmployees(emps);
      if (emps.length > 0) {
        const target =
          preferredEmployeeId && emps.some((e) => e.id === preferredEmployeeId)
            ? preferredEmployeeId
            : emps[0].id;
        setSelectedId(target);
        await loadEmployeeData(target);
      } else {
        setOverview(null);
      }
    } catch {
      setApiConnected(false);
    }
  };

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const empParam = params.get("employee_id") || undefined;
    refreshFromBackend(empParam);
  }, []);

  const handleSelectEmployee = (id: string) => {
    setSelectedId(id);
    if (apiConnected) {
      loadEmployeeData(id);
    }
  };

  const handleRetrain = async () => {
    if (!apiConnected) return;
    setTraining(true);
    try {
      await api.retrainNeural();
      if (selectedId) await loadEmployeeData(selectedId);
    } finally {
      setTraining(false);
    }
  };

  const handleDataAnalyzed = async (ov: EmployeeOverview) => {
    setOverview(ov);
    setSelectedId(ov.employee.id);
    await refreshFromBackend(ov.employee.id);
  };

  return (
    <div className="app-shell">
      <main className="main-pane">
        <header className="topbar">
          <div className="brand">
            <div className="brand-icon">
              <Cpu size={20} />
            </div>
            <div>
              <h1>Workforce AI Engine</h1>
              <p>PMS-Connected Rust Neural Analytics • MySQL • Redis</p>
            </div>
          </div>

          <div className="controls">
            <span className={`badge ${apiConnected ? "good" : "warn"}`}>
              <Server size={12} />
              {apiConnected ? "Rust AI Engine Online" : "Waiting for Rust Backend"}
            </span>

            {employees.length > 0 && (
              <select
                className="select-control"
                value={selectedId}
                onChange={(e) => handleSelectEmployee(e.target.value)}
              >
                {employees.map((e) => (
                  <option key={e.id} value={e.id}>
                    {e.full_name} ({e.department})
                  </option>
                ))}
              </select>
            )}

            <button className="btn" onClick={handleRetrain} disabled={!apiConnected || training}>
              <RefreshCw size={14} />
              {training ? "Training..." : "Retrain Neurals"}
            </button>

            <button className="btn btn-primary" onClick={() => setShowPmsModal(true)}>
              <KeyRound size={14} />
              PMS API Session / Push Data
            </button>
          </div>
        </header>

        {overview ? (
          <>
            <AttendancePanel data={overview.attendance} />
            <ProductivityPanel data={overview.productivity} />
            <NeuralInsightsPanel
              neural={overview.neural}
              team={team}
              onSelectEmployee={handleSelectEmployee}
            />
          </>
        ) : (
          <section className="panel" style={{ padding: 32, textAlign: "center" }}>
            <UploadCloud size={40} color="#818cf8" style={{ marginBottom: 12 }} />
            <h2 style={{ fontSize: 18, marginBottom: 8 }}>
              {apiConnected
                ? "Ready to Receive Data from Your Project Management System"
                : "Start the Rust AI Engine to Receive PMS Data"}
            </h2>
            <p style={{ color: "#94a3b8", fontSize: 13, maxWidth: 620, margin: "0 auto 18px" }}>
              This AI Engine analyzes real attendance logs and tasks shared by your Project
              Management System via <code>POST /api/sessions</code> →{" "}
              <code>POST /api/pms/analyze</code> or <code>POST /api/pms/ingest</code>.
            </p>
            <div style={{ display: "flex", justifyContent: "center", gap: 10 }}>
              <button className="btn btn-primary" onClick={() => setShowPmsModal(true)}>
                <KeyRound size={14} />
                Open PMS Session &amp; Data Push
              </button>
              <button className="btn" onClick={() => refreshFromBackend()}>
                <RefreshCw size={14} />
                Refresh Connection
              </button>
            </div>
          </section>
        )}
      </main>

      <ChatSidebar
        employeeId={selectedId}
        employeeName={overview?.employee.full_name ?? "No PMS Employee Loaded"}
        overview={overview}
        liveMode={apiConnected && overview !== null}
      />

      {showPmsModal && (
        <PmsIntegrationModal
          employeeId={selectedId || undefined}
          onClose={() => setShowPmsModal(false)}
          onDataAnalyzed={handleDataAnalyzed}
        />
      )}
    </div>
  );
}
