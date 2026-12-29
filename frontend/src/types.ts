export interface Employee {
  id: string;
  external_pms_id?: string | null;
  full_name: string;
  email: string;
  department: string;
  role: string;
  daily_capacity_hours: number;
  is_active: boolean;
}

export interface AttendanceAnalysis {
  employee_id: string;
  period_start: string;
  period_end: string;
  total_working_days: number;
  present_days: number;
  absent_days: number;
  half_days: number;
  leave_days: number;
  late_login_count: number;
  early_logout_count: number;
  total_working_hours: number;
  average_daily_working_hours: number;
  attendance_rate_pct: number;
  punctuality_score: number;
  overtime_hours: number;
  current_present_streak: number;
}

export interface DailyProductivityPoint {
  date: string;
  score: number;
  delta_from_prev: number;
  tasks_completed: number;
  worked_hours: number;
}

export interface ProductivityAnalysis {
  employee_id: string;
  period_start: string;
  period_end: string;
  average_daily_productivity: number;
  monthly_productivity_score: number;
  total_tasks_completed: number;
  pending_tasks: number;
  overdue_tasks: number;
  task_quality: number;
  time_efficiency: number;
  deadline_performance: number;
  daily_productivity_change: number;
  trend_direction: "improving" | "declining" | "stable" | string;
  focus_index: number;
  workload_capacity_pct: number;
  daily_series: DailyProductivityPoint[];
}

export interface CoachingAlert {
  alert_type: string;
  severity: "info" | "warning" | "critical" | string;
  title: string;
  recommendation: string;
}

export interface NeuralInsights {
  employee_id: string;
  burnout_risk_pct: number;
  burnout_level: string;
  forecast_7d_productivity: number;
  forecast_30d_productivity: number;
  deadline_hit_probability_pct: number;
  anomaly_score: number;
  anomaly_detected: boolean;
  estimated_next_task_hours: number;
  model_versions: {
    burnout_net: string;
    forecast_net: string;
    anomaly_autoencoder: string;
    intent_net: string;
  };
  alerts: CoachingAlert[];
}

export interface EmployeeOverview {
  employee: Employee;
  attendance: AttendanceAnalysis;
  productivity: ProductivityAnalysis;
  neural: NeuralInsights;
}

export interface TeamBenchmarkItem {
  employee_id: string;
  full_name: string;
  department: string;
  monthly_productivity_score: number;
  attendance_rate_pct: number;
  burnout_risk_pct: number;
  overdue_tasks: number;
  workload_capacity_pct: number;
}

export interface TeamAnalytics {
  team_size: number;
  avg_productivity_score: number;
  avg_attendance_rate_pct: number;
  avg_burnout_risk_pct: number;
  total_overdue_tasks: number;
  members: TeamBenchmarkItem[];
}

export interface ChatMetricHighlight {
  label: string;
  value: string;
  status: "good" | "warn" | "bad" | "neutral" | string;
}

export interface ChatMessageResponse {
  session_id: string;
  reply: string;
  detected_intent: string;
  confidence: number;
  employee_id?: string | null;
  highlights: ChatMetricHighlight[];
  suggested_followups: string[];
}

export interface CreateSessionResponse {
  session_token: string;
  ttl_seconds: number;
  session: {
    session_id: string;
    employee_id?: string | null;
    pms_client_name: string;
    scope: string;
    expires_at: string;
  };
}
