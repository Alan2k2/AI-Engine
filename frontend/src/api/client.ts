import type {
  ChatMessageResponse,
  CreateSessionResponse,
  Employee,
  EmployeeOverview,
  TeamAnalytics,
} from "../types";

const API_BASE = "";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
    ...init,
  });
  if (!res.ok) {
    const errText = await res.text();
    throw new Error(errText || `HTTP ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => request<{ status: string; mysql: string; redis: string }>("/api/health"),
  listEmployees: () => request<Employee[]>("/api/pms/employees"),
  getOverview: (employeeId: string) =>
    request<EmployeeOverview>(`/api/analytics/overview/${encodeURIComponent(employeeId)}`),
  getTeam: () => request<TeamAnalytics>("/api/analytics/team"),
  retrainNeural: () =>
    request<{ status: string; report: Record<string, number> }>("/api/neural/train", {
      method: "POST",
    }),
  sendChat: (payload: { session_id?: string; employee_id?: string; message: string }) =>
    request<ChatMessageResponse>("/api/chat/message", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  createSession: (payload: {
    api_key: string;
    pms_client_name: string;
    employee_id?: string;
    scope?: string;
  }) =>
    request<CreateSessionResponse>("/api/sessions", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  analyzePmsPayload: (sessionToken: string, payload: unknown) =>
    request<{ chat_session_id: string; overview: EmployeeOverview }>("/api/pms/analyze", {
      method: "POST",
      headers: {
        Authorization: `Bearer ${sessionToken}`,
      },
      body: JSON.stringify(payload),
    }),
};
