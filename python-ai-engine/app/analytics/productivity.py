from collections import defaultdict
from datetime import date, datetime, timezone
import numpy as np

from app.schemas import AttendanceLogInput, ProductivityReport, TaskInput


def _naive(dt: datetime) -> datetime:
    return dt.replace(tzinfo=None) if dt.tzinfo else dt


def analyze_productivity(
    logs: list[AttendanceLogInput],
    tasks: list[TaskInput],
    daily_capacity_hours: float = 8.0,
) -> tuple[ProductivityReport, list[float]]:
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    completed_tasks = 0
    pending_tasks = 0
    overdue_tasks = 0
    qualities: list[float] = []
    est_hours_done = 0.0
    act_hours_done = 0.0
    on_time_done = 0
    open_est_hours = 0.0

    tasks_by_date: dict[date, list[TaskInput]] = defaultdict(list)

    for t in tasks:
        due = _naive(t.due_date)
        if t.status == "completed":
            completed_tasks += 1
            if t.quality_score is not None:
                qualities.append(float(t.quality_score))
            est_hours_done += max(0.1, float(t.estimated_hours))
            act_hours_done += max(0.1, float(t.actual_hours))
            if t.completed_at is not None:
                comp = _naive(t.completed_at)
                if comp <= due:
                    on_time_done += 1
                tasks_by_date[comp.date()].append(t)
            else:
                on_time_done += 1
        elif t.status == "overdue":
            overdue_tasks += 1
            open_est_hours += max(0.5, float(t.estimated_hours - t.actual_hours))
        elif t.status in ("pending", "in_progress"):
            if due < now:
                overdue_tasks += 1
            else:
                pending_tasks += 1
            open_est_hours += max(0.5, float(t.estimated_hours - t.actual_hours))

    task_quality = round(float(np.mean(qualities)), 2) if qualities else 80.0
    if act_hours_done > 0:
        time_efficiency = round(float(np.clip((est_hours_done / act_hours_done) * 90.0, 25.0, 100.0)), 2)
    else:
        time_efficiency = 75.0

    denom = completed_tasks + overdue_tasks
    deadline_performance = round((on_time_done / denom) * 100.0, 2) if denom > 0 else 100.0

    active_wip = pending_tasks + overdue_tasks
    focus_index = round(float(np.clip(100.0 - max(0, active_wip - 2) * 8.5, 35.0, 100.0)), 2)

    weekly_cap = max(1.0, daily_capacity_hours * 5.0)
    workload_capacity_pct = round(float(np.clip((open_est_hours / weekly_cap) * 100.0, 0.0, 200.0)), 2)

    daily_scores: list[float] = []
    for log in sorted(logs, key=lambda x: x.work_date):
        if log.status in ("holiday", "weekend", "absent", "leave"):
            continue
        day_tasks = tasks_by_date.get(log.work_date, [])
        day_q_vals = [t.quality_score for t in day_tasks if t.quality_score is not None]
        day_quality = float(np.mean(day_q_vals)) if day_q_vals else task_quality

        hours_factor = float(np.clip((log.worked_hours / max(1.0, daily_capacity_hours)) * 100.0, 0.0, 105.0))
        task_bonus = min(25.0, len(day_tasks) * 12.0)
        penalty = (4.0 if log.is_late_login else 0.0) + (4.0 if log.is_early_logout else 0.0)

        score = float(
            np.clip(
                hours_factor * 0.30
                + day_quality * 0.25
                + time_efficiency * 0.20
                + deadline_performance * 0.15
                + task_bonus
                - penalty,
                0.0,
                100.0,
            )
        )
        daily_scores.append(round(score, 2))

    avg_daily_prod = round(float(np.mean(daily_scores)), 2) if daily_scores else 0.0

    period_score = round(
        float(
            np.clip(
                avg_daily_prod * 0.35
                + task_quality * 0.25
                + time_efficiency * 0.15
                + deadline_performance * 0.15
                + focus_index * 0.10,
                0.0,
                100.0,
            )
        ),
        2,
    )

    if len(daily_scores) >= 4:
        mid = len(daily_scores) // 2
        daily_change = round(float(np.mean(daily_scores[mid:]) - np.mean(daily_scores[:mid])), 2)
    elif len(daily_scores) >= 2:
        daily_change = round(float(daily_scores[-1] - daily_scores[0]), 2)
    else:
        daily_change = 0.0

    trend_direction = (
        "improving" if daily_change >= 2.0 else "declining" if daily_change <= -2.0 else "stable"
    )

    report = ProductivityReport(
        average_daily_productivity=avg_daily_prod,
        period_productivity_score=period_score,
        total_tasks_completed=completed_tasks,
        pending_tasks=pending_tasks,
        overdue_tasks=overdue_tasks,
        task_quality=task_quality,
        time_efficiency=time_efficiency,
        deadline_performance=deadline_performance,
        daily_productivity_change=daily_change,
        trend_direction=trend_direction,
        focus_index=focus_index,
        workload_capacity_pct=workload_capacity_pct,
    )
    return report, daily_scores
