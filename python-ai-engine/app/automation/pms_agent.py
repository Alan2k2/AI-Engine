from datetime import datetime, timedelta, timezone
from typing import Any, Literal, Optional
import numpy as np
from pydantic import BaseModel, Field


class CandidateEmployee(BaseModel):
    id: str
    full_name: str
    department: str = "Engineering"
    skills: list[str] = Field(default_factory=list)
    current_workload_pct: float = Field(default=50.0, ge=0, le=200)
    burnout_risk_pct: float = Field(default=25.0, ge=0, le=100)
    task_quality_avg: float = Field(default=85.0, ge=0, le=100)
    time_efficiency_pct: float = Field(default=85.0, ge=20, le=150)
    overdue_tasks: int = 0
    is_available: bool = True


class UnassignedTask(BaseModel):
    id: Optional[str] = None
    title: str
    required_skills: list[str] = Field(default_factory=list)
    priority: Literal["low", "medium", "high", "critical"] = "medium"
    estimated_hours: float = Field(default=4.0, gt=0)
    due_date: Optional[datetime] = None


class AutoAssignRequest(BaseModel):
    task: UnassignedTask
    candidates: list[CandidateEmployee]


class SprintTaskItem(BaseModel):
    id: str
    title: str
    assigned_employee_id: str
    priority: Literal["low", "medium", "high", "critical"] = "medium"
    status: Literal["pending", "in_progress", "overdue", "completed"] = "pending"
    remaining_hours: float = 4.0
    required_skills: list[str] = Field(default_factory=list)


class SprintRebalanceRequest(BaseModel):
    sprint_name: str = "Active Sprint"
    team: list[CandidateEmployee]
    tasks: list[SprintTaskItem]


class TaskEstimateRequest(BaseModel):
    title: str
    priority: Literal["low", "medium", "high", "critical"] = "medium"
    complexity: Literal["trivial", "low", "medium", "high", "very_high"] = "medium"
    subtasks_count: int = Field(default=1, ge=1, le=50)
    assignee_time_efficiency_pct: float = Field(default=85.0, ge=30, le=130)
    dependencies_count: int = Field(default=0, ge=0, le=20)


class ProjectHealthRequest(BaseModel):
    project_id: str
    project_name: str
    deadline: datetime
    total_tasks: int = Field(ge=0)
    completed_tasks: int = Field(ge=0)
    in_progress_tasks: int = Field(default=0, ge=0)
    overdue_tasks: int = Field(default=0, ge=0)
    remaining_hours: float = Field(default=0.0, ge=0)
    team_daily_velocity_hours: float = Field(default=16.0, gt=0)
    avg_team_burnout_pct: float = Field(default=30.0, ge=0, le=100)
    avg_task_quality: float = Field(default=85.0, ge=0, le=100)


class StandupDigestRequest(BaseModel):
    team_name: str = "Engineering"
    date_label: Optional[str] = None
    completed_yesterday: list[dict[str, Any]] = Field(default_factory=list)
    planned_today: list[dict[str, Any]] = Field(default_factory=list)
    blockers_or_overdue: list[dict[str, Any]] = Field(default_factory=list)
    absent_or_leave: list[str] = Field(default_factory=list)


class RuleEvalEmployee(BaseModel):
    id: str
    full_name: str
    burnout_risk_pct: float = 0.0
    late_login_count: int = 0
    overdue_tasks: int = 0
    workload_capacity_pct: float = 50.0
    daily_productivity_change: float = 0.0


class RuleEvalRequest(BaseModel):
    employees: list[RuleEvalEmployee]


def auto_assign_task(req: AutoAssignRequest) -> dict[str, Any]:
    req_skills = {s.strip().lower() for s in req.task.required_skills if s.strip()}
    ranked = []

    for emp in req.candidates:
        if not emp.is_available:
            continue
        emp_skills = {s.strip().lower() for s in emp.skills if s.strip()}
        skill_match = (
            (len(req_skills & emp_skills) / len(req_skills)) * 100.0
            if req_skills
            else 80.0
        )
        capacity_headroom = float(np.clip(120.0 - emp.current_workload_pct, 0.0, 100.0))
        burnout_safety = float(np.clip(100.0 - emp.burnout_risk_pct, 0.0, 100.0))
        overdue_penalty = min(30.0, emp.overdue_tasks * 8.0)

        priority_weight = 1.15 if req.task.priority in ("high", "critical") else 1.0
        score = (
            skill_match * 0.35
            + capacity_headroom * 0.25
            + burnout_safety * 0.20
            + (emp.task_quality_avg * 0.12 + emp.time_efficiency_pct * 0.08) * priority_weight
            - overdue_penalty
        )
        score = round(float(np.clip(score, 0.0, 100.0)), 2)

        eff_ratio = float(np.clip(100.0 / max(40.0, emp.time_efficiency_pct), 0.75, 1.75))
        predicted_hours = round(req.task.estimated_hours * eff_ratio, 2)
        on_time_prob = round(
            float(np.clip(0.45 * capacity_headroom + 0.35 * emp.time_efficiency_pct + 0.20 * burnout_safety, 15.0, 99.0)),
            2,
        )

        ranked.append(
            {
                "employee_id": emp.id,
                "full_name": emp.full_name,
                "fit_score": score,
                "skill_match_pct": round(skill_match, 1),
                "predicted_completion_hours": predicted_hours,
                "on_time_probability_pct": on_time_prob,
                "workload_after_assign_pct": round(emp.current_workload_pct + (predicted_hours / 40.0) * 100.0, 1),
                "burnout_risk_pct": emp.burnout_risk_pct,
            }
        )

    ranked.sort(key=lambda x: x["fit_score"], reverse=True)
    if not ranked:
        return {"assigned": False, "reason": "No available candidates provided.", "candidates_ranked": []}

    best = ranked[0]
    return {
        "assigned": True,
        "recommended_employee_id": best["employee_id"],
        "recommended_employee_name": best["full_name"],
        "confidence_pct": best["fit_score"],
        "predicted_completion_hours": best["predicted_completion_hours"],
        "on_time_probability_pct": best["on_time_probability_pct"],
        "laravel_action": {
            "action": "assign_task",
            "task_id": req.task.id,
            "assign_to_employee_id": best["employee_id"],
        },
        "reason": f"Best balance of skill match ({best['skill_match_pct']}%), workload headroom, and low burnout risk ({best['burnout_risk_pct']}%).",
        "candidates_ranked": ranked,
    }


def rebalance_sprint(req: SprintRebalanceRequest) -> dict[str, Any]:
    emp_map = {e.id: e.model_copy() for e in req.team if e.is_available}
    moves = []

    overloaded_ids = [
        e.id
        for e in emp_map.values()
        if e.current_workload_pct >= 95.0 or e.burnout_risk_pct >= 65.0
    ]
    movable_tasks = [
        t
        for t in req.tasks
        if t.assigned_employee_id in overloaded_ids and t.status in ("pending", "overdue")
    ]
    # Prioritize moving overdue & high-priority tasks off overloaded members
    prio_rank = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    movable_tasks.sort(key=lambda t: (0 if t.status == "overdue" else 1, prio_rank[t.priority]))

    for task in movable_tasks:
        src = emp_map[task.assigned_employee_id]
        if src.current_workload_pct < 85.0 and src.burnout_risk_pct < 60.0:
            continue

        req_skills = {s.lower() for s in task.required_skills}
        best_target = None
        best_score = -1.0
        for cand in emp_map.values():
            if cand.id == src.id or cand.current_workload_pct >= 80.0 or cand.burnout_risk_pct >= 55.0:
                continue
            cand_skills = {s.lower() for s in cand.skills}
            skill_overlap = (len(req_skills & cand_skills) / len(req_skills)) if req_skills else 0.7
            score = skill_overlap * 50.0 + (100.0 - cand.current_workload_pct) * 0.35 + (100.0 - cand.burnout_risk_pct) * 0.15
            if score > best_score:
                best_score = score
                best_target = cand

        if best_target:
            delta_pct = round((task.remaining_hours / 40.0) * 100.0, 1)
            src.current_workload_pct = max(0.0, round(src.current_workload_pct - delta_pct, 1))
            best_target.current_workload_pct = round(best_target.current_workload_pct + delta_pct, 1)
            moves.append(
                {
                    "task_id": task.id,
                    "task_title": task.title,
                    "from_employee_id": src.id,
                    "from_employee_name": src.full_name,
                    "to_employee_id": best_target.id,
                    "to_employee_name": best_target.full_name,
                    "hours_shifted": task.remaining_hours,
                    "reason": f"Relieves overload/burnout on {src.full_name}; {best_target.full_name} has capacity ({best_target.current_workload_pct}% after move).",
                }
            )

    return {
        "sprint_name": req.sprint_name,
        "rebalance_needed": len(moves) > 0,
        "total_moves": len(moves),
        "recommended_moves": moves,
        "projected_team_workloads": [
            {"employee_id": e.id, "full_name": e.full_name, "projected_workload_pct": e.current_workload_pct}
            for e in emp_map.values()
        ],
    }


def estimate_task_effort(req: TaskEstimateRequest) -> dict[str, Any]:
    base_hours = {"trivial": 1.5, "low": 3.0, "medium": 6.0, "high": 12.0, "very_high": 22.0}[req.complexity]
    subtask_factor = 1.0 + (req.subtasks_count - 1) * 0.18
    dep_factor = 1.0 + req.dependencies_count * 0.12
    eff_factor = float(np.clip(100.0 / req.assignee_time_efficiency_pct, 0.78, 1.65))

    raw_hours = base_hours * subtask_factor * dep_factor * eff_factor
    buffer_pct = 0.25 if req.complexity in ("high", "very_high") or req.dependencies_count >= 2 else 0.15
    recommended_hours = round(raw_hours * (1.0 + buffer_pct), 1)
    working_days_needed = max(1, int(np.ceil(recommended_hours / 6.5)))

    suggested_due = (datetime.now(timezone.utc) + timedelta(days=working_days_needed)).replace(
        hour=18, minute=0, second=0, microsecond=0
    )

    return {
        "title": req.title,
        "base_estimated_hours": round(raw_hours, 1),
        "risk_buffer_pct": int(buffer_pct * 100),
        "recommended_hours": recommended_hours,
        "working_days_needed": working_days_needed,
        "suggested_due_date": suggested_due.isoformat(),
        "risk_level": "high" if recommended_hours >= 20 or req.dependencies_count >= 3 else "moderate" if recommended_hours >= 10 else "low",
    }


def evaluate_project_health(req: ProjectHealthRequest) -> dict[str, Any]:
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    dl = req.deadline.replace(tzinfo=None) if req.deadline.tzinfo else req.deadline
    days_left = max(0, (dl - now).days)

    completion_pct = round((req.completed_tasks / req.total_tasks) * 100.0, 2) if req.total_tasks > 0 else 100.0
    days_required = req.remaining_hours / max(1.0, req.team_daily_velocity_hours)
    predicted_slip_days = max(0, int(np.ceil(days_required - days_left)))

    overdue_ratio = (req.overdue_tasks / max(1, req.total_tasks)) * 100.0
    health_score = float(
        np.clip(
            100.0
            - predicted_slip_days * 5.5
            - overdue_ratio * 0.9
            - max(0.0, req.avg_team_burnout_pct - 45.0) * 0.45
            - max(0.0, 85.0 - req.avg_task_quality) * 0.4,
            5.0,
            100.0,
        )
    )
    health_score = round(health_score, 2)
    status = "on_track" if health_score >= 78 else "at_risk" if health_score >= 55 else "critical"

    actions = []
    if predicted_slip_days > 0:
        actions.append({"action": "rebalance_sprint", "priority": "high", "detail": f"Project projected to slip by {predicted_slip_days} day(s); add capacity or trim scope."})
    if req.overdue_tasks > 0:
        actions.append({"action": "escalate_overdue", "priority": "high", "detail": f"{req.overdue_tasks} overdue task(s) blocking milestone completion."})
    if req.avg_team_burnout_pct >= 60.0:
        actions.append({"action": "cap_overtime", "priority": "medium", "detail": f"Team burnout average is {req.avg_team_burnout_pct}%; prevent velocity collapse."})
    if not actions:
        actions.append({"action": "none", "priority": "low", "detail": "Project delivery metrics are healthy."})

    return {
        "project_id": req.project_id,
        "project_name": req.project_name,
        "health_score": health_score,
        "status": status,
        "completion_pct": completion_pct,
        "days_until_deadline": days_left,
        "predicted_days_required": round(days_required, 1),
        "predicted_slip_days": predicted_slip_days,
        "automated_actions": actions,
    }


def generate_standup_digest(req: StandupDigestRequest) -> dict[str, Any]:
    label = req.date_label or datetime.now(timezone.utc).date().isoformat()
    done_lines = [f"- {x.get('employee', 'Member')}: {x.get('title', 'Task')}" for x in req.completed_yesterday] or ["- No completed items logged."]
    plan_lines = [f"- {x.get('employee', 'Member')}: {x.get('title', 'Task')}" for x in req.planned_today] or ["- No planned tasks logged."]
    blk_lines = [f"- [BLOCKER] {x.get('employee', 'Member')}: {x.get('title', 'Issue')} ({x.get('reason', 'Overdue')})" for x in req.blockers_or_overdue] or ["- Zero blockers reported."]
    absent_str = ", ".join(req.absent_or_leave) if req.absent_or_leave else "Full attendance"

    markdown = (
        f"### Daily AI Standup Digest — {req.team_name} ({label})\n"
        f"**Attendance Note:** {absent_str}\n\n"
        f"**Completed Yesterday ({len(req.completed_yesterday)}):**\n" + "\n".join(done_lines) + "\n\n"
        f"**Planned Today ({len(req.planned_today)}):**\n" + "\n".join(plan_lines) + "\n\n"
        f"**Blockers & Overdue Risks ({len(req.blockers_or_overdue)}):**\n" + "\n".join(blk_lines)
    )

    return {
        "team_name": req.team_name,
        "date": label,
        "counts": {
            "completed": len(req.completed_yesterday),
            "planned": len(req.planned_today),
            "blockers": len(req.blockers_or_overdue),
            "absent_or_leave": len(req.absent_or_leave),
        },
        "digest_markdown": markdown,
    }


def evaluate_automation_rules(req: RuleEvalRequest) -> dict[str, Any]:
    triggered_actions = []
    for emp in req.employees:
        if emp.burnout_risk_pct >= 70.0:
            triggered_actions.append(
                {
                    "employee_id": emp.id,
                    "employee_name": emp.full_name,
                    "rule": "burnout_critical",
                    "laravel_action": "schedule_1on1_and_cap_overtime",
                    "severity": "critical",
                    "message": f"Burnout risk reached {emp.burnout_risk_pct}%; auto-pause non-critical assignments.",
                }
            )
        if emp.workload_capacity_pct >= 115.0:
            triggered_actions.append(
                {
                    "employee_id": emp.id,
                    "employee_name": emp.full_name,
                    "rule": "capacity_overload",
                    "laravel_action": "trigger_sprint_rebalance",
                    "severity": "warning",
                    "message": f"Workload at {emp.workload_capacity_pct}% capacity; offload pending tasks.",
                }
            )
        if emp.overdue_tasks >= 2:
            triggered_actions.append(
                {
                    "employee_id": emp.id,
                    "employee_name": emp.full_name,
                    "rule": "overdue_cluster",
                    "laravel_action": "notify_project_manager",
                    "severity": "warning",
                    "message": f"{emp.overdue_tasks} overdue tasks require immediate triage.",
                }
            )
        if emp.late_login_count >= 4:
            triggered_actions.append(
                {
                    "employee_id": emp.id,
                    "employee_name": emp.full_name,
                    "rule": "punctuality_alert",
                    "laravel_action": "send_shift_checkin_reminder",
                    "severity": "info",
                    "message": f"{emp.late_login_count} late logins detected in period.",
                }
            )

    return {
        "evaluated_employees": len(req.employees),
        "triggered_count": len(triggered_actions),
        "actions": triggered_actions,
    }
