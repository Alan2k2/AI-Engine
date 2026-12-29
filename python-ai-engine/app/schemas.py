from datetime import date, datetime
from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


class EmployeeInput(BaseModel):
    id: str
    full_name: str
    email: Optional[str] = None
    department: str = "General"
    role: str = "employee"
    daily_capacity_hours: float = 8.0


class AttendanceLogInput(BaseModel):
    work_date: date
    status: Literal["present", "absent", "half_day", "leave", "holiday", "weekend"]
    login_time: Optional[datetime] = None
    logout_time: Optional[datetime] = None
    worked_hours: float = 0.0
    is_late_login: bool = False
    late_minutes: int = 0
    is_early_logout: bool = False
    early_logout_minutes: int = 0
    leave_type: Optional[str] = None


class TaskInput(BaseModel):
    id: str
    project_id: Optional[str] = None
    title: str
    priority: Literal["low", "medium", "high", "critical"] = "medium"
    status: Literal["pending", "in_progress", "completed", "overdue", "cancelled"] = "pending"
    estimated_hours: float = 2.0
    actual_hours: float = 0.0
    quality_score: Optional[float] = Field(default=None, ge=0, le=100)
    due_date: datetime
    completed_at: Optional[datetime] = None


class AnalyzeRequest(BaseModel):
    employee: EmployeeInput
    attendance_logs: list[AttendanceLogInput] = Field(default_factory=list)
    tasks: list[TaskInput] = Field(default_factory=list)
    periods: list[Literal["daily", "weekly", "monthly", "yearly"]] = Field(
        default_factory=lambda: ["daily", "weekly", "monthly", "yearly"]
    )
    callback_url: Optional[str] = Field(
        default=None,
        description="Optional Laravel webhook URL where the AI Engine will POST the finished report",
    )


class TeamAnalyzeRequest(BaseModel):
    employees_data: list[AnalyzeRequest]
    callback_url: Optional[str] = None


class AttendanceReport(BaseModel):
    total_working_days: int
    present_days: int
    absent_days: int
    half_days: int
    leave_days: int
    late_login_count: int
    early_logout_count: int
    total_working_hours: float
    average_daily_working_hours: float
    attendance_rate_pct: float
    punctuality_score: float
    overtime_hours: float
    current_present_streak: int


class ProductivityReport(BaseModel):
    average_daily_productivity: float
    period_productivity_score: float
    total_tasks_completed: int
    pending_tasks: int
    overdue_tasks: int
    task_quality: float
    time_efficiency: float
    deadline_performance: float
    daily_productivity_change: float
    trend_direction: Literal["improving", "declining", "stable"]
    focus_index: float
    workload_capacity_pct: float


class PeriodBucketReport(BaseModel):
    period_key: str
    start_date: str
    end_date: str
    attendance: AttendanceReport
    productivity: ProductivityReport


class CoachingRecommendation(BaseModel):
    severity: Literal["info", "warning", "critical"]
    category: str
    title: str
    action: str


class NeuralPredictions(BaseModel):
    engine: str
    burnout_risk_pct: float
    burnout_level: Literal["low", "moderate", "high", "critical"]
    forecast_next_day_score: float
    forecast_next_week_score: float
    forecast_next_month_score: float
    forecast_next_year_score: float
    deadline_hit_probability_pct: float
    anomaly_score: float
    anomaly_detected: bool
    performance_segment: str
    estimated_next_task_hours: float
    correlations: dict[str, float]
    recommendations: list[CoachingRecommendation]


class FullAnalysisReport(BaseModel):
    report_id: str
    generated_at: str
    employee: EmployeeInput
    overall_attendance: AttendanceReport
    overall_productivity: ProductivityReport
    daily_reports: list[PeriodBucketReport] = Field(default_factory=list)
    weekly_reports: list[PeriodBucketReport] = Field(default_factory=list)
    monthly_reports: list[PeriodBucketReport] = Field(default_factory=list)
    yearly_reports: list[PeriodBucketReport] = Field(default_factory=list)
    ai_predictions: NeuralPredictions
    callback_dispatched: bool = False


class CreateSessionRequest(BaseModel):
    api_key: str
    client_name: str = "Laravel-PMS"
    employee_id: Optional[str] = None
    scope: Literal["employee", "manager", "admin", "pms_service"] = "pms_service"


class ChatRequest(BaseModel):
    report_id: Optional[str] = None
    employee_id: Optional[str] = None
    session_id: Optional[str] = None
    message: str


class VisionCheckInResponse(BaseModel):
    face_detected: bool
    faces_count: int
    image_quality_score: float
    blur_score: float
    brightness_score: float
    verified: bool
    notes: str
    metadata: dict[str, Any] = Field(default_factory=dict)
