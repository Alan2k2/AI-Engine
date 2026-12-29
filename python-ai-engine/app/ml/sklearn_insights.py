import numpy as np

from app.schemas import (
    AttendanceLogInput,
    AttendanceReport,
    CoachingRecommendation,
    NeuralPredictions,
    ProductivityReport,
)


def classify_performance_segment(
    attendance: AttendanceReport,
    productivity: ProductivityReport,
    burnout_risk_pct: float,
) -> str:
    if burnout_risk_pct >= 65.0:
        return "Burnout Risk / Overloaded"
    if productivity.period_productivity_score >= 85.0 and attendance.attendance_rate_pct >= 88.0:
        return "Star Performer"
    if productivity.period_productivity_score >= 70.0 and attendance.attendance_rate_pct >= 78.0:
        return "Steady Contributor"
    if productivity.overdue_tasks >= 2 or attendance.late_login_count >= 4:
        return "Needs Coaching & Support"
    return "Developing / Ramp-Up"


def compute_correlations(
    logs: list[AttendanceLogInput],
    daily_scores: list[float],
) -> dict[str, float]:
    active_hours = [
        float(l.worked_hours)
        for l in sorted(logs, key=lambda x: x.work_date)
        if l.status not in ("holiday", "weekend", "absent", "leave")
    ]
    n = min(len(active_hours), len(daily_scores))
    if n < 3:
        return {"worked_hours_vs_productivity": 0.0}

    h = np.array(active_hours[:n], dtype=float)
    s = np.array(daily_scores[:n], dtype=float)
    if np.std(h) < 1e-6 or np.std(s) < 1e-6:
        corr = 0.0
    else:
        corr = float(np.corrcoef(h, s)[0, 1])

    return {"worked_hours_vs_productivity": round(corr, 3)}


def build_recommendations(
    attendance: AttendanceReport,
    productivity: ProductivityReport,
    burnout_risk_pct: float,
    anomaly_detected: bool,
) -> list[CoachingRecommendation]:
    recs: list[CoachingRecommendation] = []

    if burnout_risk_pct >= 70.0:
        recs.append(
            CoachingRecommendation(
                severity="critical",
                category="burnout",
                title=f"Critical Burnout Risk ({burnout_risk_pct}%)",
                action="Redistribute overdue tasks, cap overtime hours, and schedule a manager 1:1.",
            )
        )
    elif burnout_risk_pct >= 45.0:
        recs.append(
            CoachingRecommendation(
                severity="warning",
                category="burnout",
                title=f"Elevated Burnout Watch ({burnout_risk_pct}%)",
                action="Monitor overtime and late-login trend over the next 5 working days.",
            )
        )

    if productivity.overdue_tasks > 0:
        recs.append(
            CoachingRecommendation(
                severity="critical" if productivity.overdue_tasks >= 2 else "warning",
                category="deadlines",
                title=f"{productivity.overdue_tasks} Overdue Task(s)",
                action="Triage overdue tasks in Laravel PMS and re-baseline sprint estimates.",
            )
        )

    if attendance.late_login_count >= 3:
        recs.append(
            CoachingRecommendation(
                severity="warning",
                category="punctuality",
                title=f"Frequent Late Logins ({attendance.late_login_count})",
                action="Review shift alignment or enable flexible core hours.",
            )
        )

    if productivity.daily_productivity_change <= -4.0:
        recs.append(
            CoachingRecommendation(
                severity="warning",
                category="trend",
                title=f"Productivity Declining ({productivity.daily_productivity_change} pts)",
                action="Check for blockers, high WIP context switching, or unclear requirements.",
            )
        )

    if anomaly_detected:
        recs.append(
            CoachingRecommendation(
                severity="warning",
                category="anomaly",
                title="Behavioral Anomaly Detected by Autoencoder",
                action="Recent hours/output deviate from baseline; verify attendance & workload.",
            )
        )

    if not recs:
        recs.append(
            CoachingRecommendation(
                severity="info",
                category="healthy",
                title="Balanced & Sustainable Performance",
                action="Attendance, task quality, and velocity are healthy. Maintain current pace.",
            )
        )

    return recs


def assemble_neural_predictions(
    raw_pred: dict,
    attendance: AttendanceReport,
    productivity: ProductivityReport,
    logs: list[AttendanceLogInput],
    daily_scores: list[float],
) -> NeuralPredictions:
    eff_factor = float(np.clip(100.0 / max(40.0, productivity.time_efficiency), 0.75, 1.8))
    est_next_hours = round(4.0 * eff_factor, 2)
    segment = classify_performance_segment(
        attendance, productivity, float(raw_pred["burnout_risk_pct"])
    )
    corrs = compute_correlations(logs, daily_scores)
    recs = build_recommendations(
        attendance,
        productivity,
        float(raw_pred["burnout_risk_pct"]),
        bool(raw_pred["anomaly_detected"]),
    )

    return NeuralPredictions(
        engine=str(raw_pred["engine"]),
        burnout_risk_pct=float(raw_pred["burnout_risk_pct"]),
        burnout_level=raw_pred["burnout_level"],
        forecast_next_day_score=float(raw_pred["forecast_next_day_score"]),
        forecast_next_week_score=float(raw_pred["forecast_next_week_score"]),
        forecast_next_month_score=float(raw_pred["forecast_next_month_score"]),
        forecast_next_year_score=float(raw_pred["forecast_next_year_score"]),
        deadline_hit_probability_pct=float(raw_pred["deadline_hit_probability_pct"]),
        anomaly_score=float(raw_pred["anomaly_score"]),
        anomaly_detected=bool(raw_pred["anomaly_detected"]),
        performance_segment=segment,
        estimated_next_task_hours=est_next_hours,
        correlations=corrs,
        recommendations=recs,
    )
