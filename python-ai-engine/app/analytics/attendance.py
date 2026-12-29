from app.schemas import AttendanceLogInput, AttendanceReport


def analyze_attendance(
    logs: list[AttendanceLogInput],
    standard_daily_hours: float = 8.0,
) -> AttendanceReport:
    sorted_logs = sorted(logs, key=lambda x: x.work_date)

    total_working_days = 0
    present_days = 0
    absent_days = 0
    half_days = 0
    leave_days = 0
    late_login_count = 0
    early_logout_count = 0
    total_working_hours = 0.0
    overtime_hours = 0.0
    active_worked_days = 0
    current_present_streak = 0

    for log in sorted_logs:
        if log.status in ("holiday", "weekend"):
            continue

        total_working_days += 1
        if log.status == "present":
            present_days += 1
            active_worked_days += 1
            current_present_streak += 1
        elif log.status == "half_day":
            half_days += 1
            active_worked_days += 1
            current_present_streak += 1
        elif log.status == "absent":
            absent_days += 1
            current_present_streak = 0
        elif log.status == "leave":
            leave_days += 1
            current_present_streak = 0

        if log.is_late_login:
            late_login_count += 1
        if log.is_early_logout:
            early_logout_count += 1

        total_working_hours += float(log.worked_hours)
        if log.worked_hours > standard_daily_hours:
            overtime_hours += float(log.worked_hours - standard_daily_hours)

    avg_daily_hours = (
        round(total_working_hours / active_worked_days, 2) if active_worked_days > 0 else 0.0
    )
    effective_present = present_days + (half_days * 0.5)
    attendance_rate_pct = (
        round((effective_present / total_working_days) * 100.0, 2)
        if total_working_days > 0
        else 0.0
    )

    if active_worked_days > 0:
        violations = (late_login_count * 0.65) + (early_logout_count * 0.35)
        punctuality_score = round(
            max(0.0, min(100.0, 100.0 - (violations / active_worked_days) * 100.0)), 2
        )
    else:
        punctuality_score = 100.0

    return AttendanceReport(
        total_working_days=total_working_days,
        present_days=present_days,
        absent_days=absent_days,
        half_days=half_days,
        leave_days=leave_days,
        late_login_count=late_login_count,
        early_logout_count=early_logout_count,
        total_working_hours=round(total_working_hours, 2),
        average_daily_working_hours=avg_daily_hours,
        attendance_rate_pct=attendance_rate_pct,
        punctuality_score=punctuality_score,
        overtime_hours=round(overtime_hours, 2),
        current_present_streak=current_present_streak,
    )
