from collections import defaultdict
from datetime import date

from app.analytics.attendance import analyze_attendance
from app.analytics.productivity import analyze_productivity
from app.schemas import AttendanceLogInput, PeriodBucketReport, TaskInput


def _bucket_key(d: date, granularity: str) -> str:
    if granularity == "daily":
        return d.isoformat()
    if granularity == "weekly":
        iso = d.isocalendar()
        return f"{iso.year}-W{iso.week:02d}"
    if granularity == "monthly":
        return f"{d.year}-{d.month:02d}"
    if granularity == "yearly":
        return str(d.year)
    return d.isoformat()


def _task_ref_date(t: TaskInput) -> date:
    if t.completed_at is not None:
        return t.completed_at.date()
    return t.due_date.date()


def build_period_reports(
    logs: list[AttendanceLogInput],
    tasks: list[TaskInput],
    granularity: str,
    daily_capacity_hours: float = 8.0,
) -> list[PeriodBucketReport]:
    log_buckets: dict[str, list[AttendanceLogInput]] = defaultdict(list)
    task_buckets: dict[str, list[TaskInput]] = defaultdict(list)
    date_bounds: dict[str, list[date]] = defaultdict(list)

    for log in logs:
        k = _bucket_key(log.work_date, granularity)
        log_buckets[k].append(log)
        date_bounds[k].append(log.work_date)

    for t in tasks:
        ref = _task_ref_date(t)
        k = _bucket_key(ref, granularity)
        task_buckets[k].append(t)
        date_bounds[k].append(ref)

    all_keys = sorted(set(log_buckets.keys()) | set(task_buckets.keys()))
    reports: list[PeriodBucketReport] = []

    for key in all_keys:
        b_logs = log_buckets.get(key, [])
        b_tasks = task_buckets.get(key, [])
        dates = date_bounds[key]
        att = analyze_attendance(b_logs, standard_daily_hours=daily_capacity_hours)
        prod, _ = analyze_productivity(b_logs, b_tasks, daily_capacity_hours=daily_capacity_hours)

        reports.append(
            PeriodBucketReport(
                period_key=key,
                start_date=min(dates).isoformat(),
                end_date=max(dates).isoformat(),
                attendance=att,
                productivity=prod,
            )
        )

    return reports
