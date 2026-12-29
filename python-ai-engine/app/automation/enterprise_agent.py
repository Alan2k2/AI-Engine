from datetime import datetime, timezone
import uuid
from typing import Any, Literal, Optional
import numpy as np
from pydantic import BaseModel, Field


# --- 1. AI Performance Appraisal & Increment Advisor ---

class AppraisalRequest(BaseModel):
    employee_id: str
    employee_name: str
    department: str = "Engineering"
    period_label: str = "FY 2026"
    attendance_rate_pct: float = Field(ge=0, le=100)
    punctuality_score: float = Field(ge=0, le=100)
    productivity_score: float = Field(ge=0, le=100)
    task_quality: float = Field(ge=0, le=100)
    deadline_performance: float = Field(ge=0, le=100)
    tasks_completed: int = Field(ge=0)
    overdue_tasks: int = Field(default=0, ge=0)


def generate_appraisal(req: AppraisalRequest) -> dict[str, Any]:
    weighted = (
        req.productivity_score * 0.30
        + req.task_quality * 0.25
        + req.deadline_performance * 0.20
        + req.attendance_rate_pct * 0.15
        + req.punctuality_score * 0.10
    )
    rating = round(float(np.clip(1.0 + (weighted / 100.0) * 4.0, 1.0, 5.0)), 2)

    if rating >= 4.4:
        tier = "Exceeds Expectations (Top Talent)"
        increment_band = "12% - 18% + Promotion Track"
    elif rating >= 3.7:
        tier = "Strong Performer"
        increment_band = "8% - 12%"
    elif rating >= 3.0:
        tier = "Meets Expectations"
        increment_band = "4% - 7%"
    else:
        tier = "Performance Improvement Plan (PIP)"
        increment_band = "0% — 60-Day Coaching Plan"

    strengths = []
    growth = []
    if req.task_quality >= 88:
        strengths.append(f"High deliverable quality ({req.task_quality}%)")
    else:
        growth.append(f"Raise QA/review quality from {req.task_quality}% toward 88%+")
    if req.deadline_performance >= 85:
        strengths.append(f"Reliable deadline adherence ({req.deadline_performance}%)")
    else:
        growth.append(f"Improve on-time delivery ({req.deadline_performance}%) and reduce overdue backlog ({req.overdue_tasks})")
    if req.attendance_rate_pct >= 90 and req.punctuality_score >= 85:
        strengths.append(f"Consistent attendance ({req.attendance_rate_pct}%) & punctuality ({req.punctuality_score})")
    else:
        growth.append("Improve shift consistency and reduce late logins/unplanned absences")

    return {
        "employee_id": req.employee_id,
        "employee_name": req.employee_name,
        "period": req.period_label,
        "composite_score": round(weighted, 2),
        "rating_out_of_5": rating,
        "performance_tier": tier,
        "recommended_increment_band": increment_band,
        "strengths": strengths or ["Steady contribution across period"],
        "growth_areas": growth or ["Ready for cross-team leadership & mentoring"],
        "executive_summary": f"{req.employee_name} achieved a {rating}/5.0 ({tier}) rating in {req.period_label} with {req.tasks_completed} tasks completed and {req.task_quality}% quality.",
    }


# --- 2. AI Attrition & Retention Intervention ---

class RetentionRequest(BaseModel):
    employee_id: str
    employee_name: str
    burnout_risk_pct: float = Field(ge=0, le=100)
    overtime_hours_monthly: float = Field(default=0.0, ge=0)
    productivity_change_pts: float = 0.0
    late_logins_monthly: int = Field(default=0, ge=0)
    months_since_last_raise: int = Field(default=6, ge=0)
    tenure_months: int = Field(default=12, ge=0)


def evaluate_retention_risk(req: RetentionRequest) -> dict[str, Any]:
    ot_factor = min(1.0, req.overtime_hours_monthly / 30.0)
    raise_factor = min(1.0, max(0.0, (req.months_since_last_raise - 10) / 18.0))
    decline_factor = min(1.0, max(0.0, -req.productivity_change_pts / 20.0))
    late_factor = min(1.0, req.late_logins_monthly / 8.0)

    flight_risk = round(
        float(
            np.clip(
                (req.burnout_risk_pct * 0.42)
                + (ot_factor * 20.0)
                + (raise_factor * 18.0)
                + (decline_factor * 12.0)
                + (late_factor * 8.0),
                5.0,
                98.0,
            )
        ),
        2,
    )
    level = "critical" if flight_risk >= 70 else "high" if flight_risk >= 50 else "moderate" if flight_risk >= 30 else "low"

    drivers = []
    actions = []
    if req.burnout_risk_pct >= 55:
        drivers.append(f"High burnout ({req.burnout_risk_pct}%)")
        actions.append("Enforce immediate overtime cap & redistribute sprint load")
    if req.months_since_last_raise >= 14:
        drivers.append(f"{req.months_since_last_raise} months since last compensation review")
        actions.append("Trigger off-cycle HR compensation & career progression review")
    if req.productivity_change_pts <= -5:
        drivers.append(f"Declining engagement ({req.productivity_change_pts:+.1f} pts)")
        actions.append("Schedule supportive skip-level 1:1 to uncover blockers")
    if not actions:
        actions.append("Maintain quarterly recognition and growth check-ins")

    return {
        "employee_id": req.employee_id,
        "employee_name": req.employee_name,
        "attrition_risk_pct": flight_risk,
        "risk_level": level,
        "primary_drivers": drivers or ["No elevated attrition signals"],
        "retention_actions": actions,
        "hr_escalation_required": flight_risk >= 65.0,
    }


# --- 3. AI Client SLA & Penalty Guard ---

class SlaGuardRequest(BaseModel):
    project_id: str
    project_name: str
    client_name: str
    sla_deadline_days_left: int = Field(ge=0)
    remaining_hours: float = Field(ge=0)
    daily_team_capacity_hours: float = Field(gt=0)
    open_critical_bugs: int = Field(default=0, ge=0)
    contract_penalty_usd_per_day: float = Field(default=500.0, ge=0)


def evaluate_sla_guard(req: SlaGuardRequest) -> dict[str, Any]:
    days_needed = req.remaining_hours / req.daily_team_capacity_hours
    slip_days = max(0, int(np.ceil(days_needed - req.sla_deadline_days_left)))
    breach_prob = round(
        float(np.clip(slip_days * 24.0 + req.open_critical_bugs * 14.0 + (10.0 if days_needed > req.sla_deadline_days_left * 0.85 else 0.0), 4.0, 99.0)),
        2,
    )
    penalty_exposure = round(slip_days * req.contract_penalty_usd_per_day, 2)
    tier = "Executive (L3)" if breach_prob >= 70 else "Delivery Manager (L2)" if breach_prob >= 40 else "Standard Monitor (L1)"

    client_email = (
        f"Subject: Proactive Delivery Update — {req.project_name}\n\n"
        f"Dear {req.client_name} Team,\n"
        f"Our AI delivery monitor shows {req.remaining_hours}h remaining with {req.sla_deadline_days_left} day(s) to milestone. "
        + (
            f"We have proactively mobilized extra engineering capacity to eliminate a projected {slip_days}-day risk and resolve {req.open_critical_bugs} critical item(s)."
            if slip_days > 0 or req.open_critical_bugs > 0
            else "All SLA milestones remain green and on schedule."
        )
        + "\n\nBest regards,\nDelivery Operations"
    )

    return {
        "project_id": req.project_id,
        "project_name": req.project_name,
        "client_name": req.client_name,
        "sla_breach_probability_pct": breach_prob,
        "projected_slip_days": slip_days,
        "financial_penalty_exposure_usd": penalty_exposure,
        "escalation_tier": tier,
        "proactive_client_email_draft": client_email,
    }


# --- 4. AI Budget & Burn-Rate Forecaster ---

class BudgetForecastRequest(BaseModel):
    project_name: str
    total_budget_usd: float = Field(gt=0)
    spent_to_date_usd: float = Field(ge=0)
    completion_pct: float = Field(ge=1, le=100)
    remaining_estimated_hours: float = Field(ge=0)
    blended_hourly_rate_usd: float = Field(default=65.0, gt=0)


def forecast_project_budget(req: BudgetForecastRequest) -> dict[str, Any]:
    earned_value = req.total_budget_usd * (req.completion_pct / 100.0)
    cpi = round(earned_value / max(1.0, req.spent_to_date_usd), 3)
    projected_remaining = req.remaining_estimated_hours * req.blended_hourly_rate_usd
    projected_final_cost = round(req.spent_to_date_usd + projected_remaining, 2)
    variance = round(req.total_budget_usd - projected_final_cost, 2)
    overrun_pct = round(((projected_final_cost - req.total_budget_usd) / req.total_budget_usd) * 100.0, 2)

    status = "under_budget" if variance >= 0 else "over_budget_warning" if overrun_pct < 15 else "budget_critical"
    actions = []
    if variance < 0:
        actions.append(f"Projected overrun of ${abs(variance):,.2f} ({overrun_pct}%); freeze non-essential scope changes.")
        actions.append("Shift junior/mid tasks from senior rate bands to protect gross margin.")
    else:
        actions.append(f"Healthy margin: projected ${variance:,.2f} under budget (CPI {cpi}).")

    return {
        "project_name": req.project_name,
        "budget_status": status,
        "cost_performance_index_cpi": cpi,
        "total_budget_usd": req.total_budget_usd,
        "spent_to_date_usd": req.spent_to_date_usd,
        "projected_final_cost_usd": projected_final_cost,
        "variance_usd": variance,
        "overrun_pct": overrun_pct,
        "margin_actions": actions,
    }


# --- 5. AI Skill-Gap & Bus-Factor Analyzer ---

class TeamSkillMember(BaseModel):
    full_name: str
    skills: list[str]


class SkillGapRequest(BaseModel):
    project_name: str
    required_skills: list[str]
    team: list[TeamSkillMember]


def analyze_skill_gaps(req: SkillGapRequest) -> dict[str, Any]:
    coverage: dict[str, list[str]] = {}
    for sk in req.required_skills:
        k = sk.strip().lower()
        if not k:
            continue
        holders = [m.full_name for m in req.team if any(s.strip().lower() == k for s in m.skills)]
        coverage[sk] = holders

    missing = [sk for sk, h in coverage.items() if len(h) == 0]
    bus_factor_one = [{"skill": sk, "sole_owner": h[0]} for sk, h in coverage.items() if len(h) == 1]
    well_covered = [sk for sk, h in coverage.items() if len(h) >= 2]

    readiness = round(((len(req.required_skills) - len(missing)) / max(1, len(req.required_skills))) * 100.0, 2)
    recs = []
    if missing:
        recs.append(f"Hire or contract specialists for missing skills: {', '.join(missing)}.")
    if bus_factor_one:
        recs.append(
            "Cross-train backup owners for single-point-of-failure skills: "
            + ", ".join([f"{b['skill']} ({b['sole_owner']})" for b in bus_factor_one])
            + "."
        )
    if not recs:
        recs.append("Team has resilient multi-owner coverage across all required skills.")

    return {
        "project_name": req.project_name,
        "skill_readiness_pct": readiness,
        "missing_skills": missing,
        "bus_factor_one_risks": bus_factor_one,
        "well_covered_skills": well_covered,
        "recommendations": recs,
    }


# --- 6. Automated AI Job Schedule Registry ---

class ScheduleCreateRequest(BaseModel):
    name: str
    cron_expression: str  # e.g. "0 9 * * 1-5"
    workflow_type: Literal["daily_standup", "burnout_sweep", "weekly_report", "sla_check", "monthly_appraisal"]
    target_email: Optional[str] = None
    enabled: bool = True


_schedules: list[dict[str, Any]] = [
    {
        "id": "sch_daily_standup",
        "name": "Daily 09:00 Standup Digest",
        "cron_expression": "0 9 * * 1-5",
        "workflow_type": "daily_standup",
        "target_email": "manager@company.com",
        "enabled": True,
        "last_run_at": None,
        "run_count": 0,
    },
    {
        "id": "sch_burnout_sweep",
        "name": "Daily 18:30 Burnout & Overdue Sweep",
        "cron_expression": "30 18 * * 1-5",
        "workflow_type": "burnout_sweep",
        "target_email": "hr@company.com",
        "enabled": True,
        "last_run_at": None,
        "run_count": 0,
    },
    {
        "id": "sch_weekly_exec",
        "name": "Weekly Friday Executive Productivity Report",
        "cron_expression": "0 17 * * 5",
        "workflow_type": "weekly_report",
        "target_email": "ceo@company.com",
        "enabled": True,
        "last_run_at": None,
        "run_count": 0,
    },
]


def list_schedules() -> list[dict[str, Any]]:
    return _schedules


def add_schedule(req: ScheduleCreateRequest) -> dict[str, Any]:
    item = {
        "id": f"sch_{uuid.uuid4().hex[:8]}",
        "name": req.name,
        "cron_expression": req.cron_expression,
        "workflow_type": req.workflow_type,
        "target_email": req.target_email,
        "enabled": req.enabled,
        "last_run_at": None,
        "run_count": 0,
    }
    _schedules.append(item)
    return item


def trigger_schedule_now(schedule_id: str) -> Optional[dict[str, Any]]:
    for s in _schedules:
        if s["id"] == schedule_id:
            s["last_run_at"] = datetime.now(timezone.utc).isoformat()
            s["run_count"] += 1
            return {
                "triggered": True,
                "schedule": s,
                "status": f"Executed '{s['name']}' ({s['workflow_type']}) successfully.",
            }
    return None
