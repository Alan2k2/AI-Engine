from typing import Any


def answer_from_report(report: dict[str, Any], message: str) -> dict[str, Any]:
    text = message.lower()
    emp = report["employee"]
    att = report["overall_attendance"]
    prod = report["overall_productivity"]
    ai = report["ai_predictions"]

    if any(k in text for k in ("yearly", "annual", "year")):
        yearly = report.get("yearly_reports", [])
        lines = [
            f"• {y['period_key']}: Score {y['productivity']['period_productivity_score']}/100 | "
            f"Attendance {y['attendance']['attendance_rate_pct']}% | "
            f"Hours {y['attendance']['total_working_hours']}h | "
            f"Completed {y['productivity']['total_tasks_completed']} tasks"
            for y in yearly
        ]
        reply = (
            f"Yearly Analysis for {emp['full_name']}:\n"
            + ("\n".join(lines) if lines else "No yearly buckets available.")
            + f"\nProjected Next-Year Score: {ai['forecast_next_year_score']}/100."
        )
        intent = "yearly_report"
    elif any(k in text for k in ("monthly", "month")):
        monthly = report.get("monthly_reports", [])
        lines = [
            f"• {m['period_key']}: Score {m['productivity']['period_productivity_score']}/100 | "
            f"Attendance {m['attendance']['attendance_rate_pct']}% | "
            f"Overdue {m['productivity']['overdue_tasks']}"
            for m in monthly[-6:]
        ]
        reply = (
            f"Monthly Analysis for {emp['full_name']}:\n"
            + ("\n".join(lines) if lines else "No monthly buckets available.")
            + f"\nProjected Next-Month Score: {ai['forecast_next_month_score']}/100."
        )
        intent = "monthly_report"
    elif any(k in text for k in ("weekly", "week")):
        weekly = report.get("weekly_reports", [])
        lines = [
            f"• {w['period_key']}: Score {w['productivity']['period_productivity_score']}/100 | "
            f"Hours {w['attendance']['total_working_hours']}h | "
            f"Tasks {w['productivity']['total_tasks_completed']}"
            for w in weekly[-6:]
        ]
        reply = (
            f"Weekly Analysis for {emp['full_name']}:\n"
            + ("\n".join(lines) if lines else "No weekly buckets available.")
            + f"\nProjected Next-Week Score: {ai['forecast_next_week_score']}/100."
        )
        intent = "weekly_report"
    elif any(k in text for k in ("burnout", "risk", "stress", "anomaly", "overtime")):
        reply = (
            f"AI Burnout & Anomaly Report for {emp['full_name']}:\n"
            f"• Burnout Risk: {ai['burnout_risk_pct']}% ({ai['burnout_level'].upper()})\n"
            f"• Performance Segment: {ai['performance_segment']}\n"
            f"• Autoencoder Anomaly Score: {ai['anomaly_score']} "
            f"({'ANOMALY DETECTED' if ai['anomaly_detected'] else 'Normal'})\n"
            f"• Overtime: {att['overtime_hours']}h | Late Logins: {att['late_login_count']} | Overdue Tasks: {prod['overdue_tasks']}"
        )
        intent = "burnout_analysis"
    elif any(k in text for k in ("attendance", "present", "absent", "late", "early", "leave", "hours")):
        reply = (
            f"Attendance Summary for {emp['full_name']}:\n"
            f"• Working Days: {att['total_working_days']} | Present: {att['present_days']} | Half: {att['half_days']} | Leave: {att['leave_days']} | Absent: {att['absent_days']}\n"
            f"• Late Logins: {att['late_login_count']} | Early Logouts: {att['early_logout_count']} | Punctuality: {att['punctuality_score']}/100\n"
            f"• Total Hours: {att['total_working_hours']}h | Avg Daily: {att['average_daily_working_hours']}h | Overtime: {att['overtime_hours']}h"
        )
        intent = "attendance_analysis"
    elif any(k in text for k in ("coach", "recommend", "improve", "advice")):
        recs = ai.get("recommendations", [])
        lines = [f"• [{r['severity'].upper()}] {r['title']}: {r['action']}" for r in recs]
        reply = f"AI Coaching Recommendations for {emp['full_name']}:\n" + "\n".join(lines)
        intent = "coaching"
    else:
        reply = (
            f"Executive AI Summary for {emp['full_name']} ({emp['department']}):\n"
            f"• Attendance: {att['present_days']}/{att['total_working_days']} present ({att['attendance_rate_pct']}%), {att['total_working_hours']}h total ({att['average_daily_working_hours']}h/day).\n"
            f"• Productivity: Score {prod['period_productivity_score']}/100 ({prod['daily_productivity_change']:+.1f} pts {prod['trend_direction']}), "
            f"{prod['total_tasks_completed']} completed, {prod['pending_tasks']} pending, {prod['overdue_tasks']} overdue.\n"
            f"• AI Forecast ({ai['engine']}): Day {ai['forecast_next_day_score']} | Week {ai['forecast_next_week_score']} | Month {ai['forecast_next_month_score']} | Year {ai['forecast_next_year_score']}.\n"
            f"• Burnout Risk: {ai['burnout_risk_pct']}% ({ai['burnout_level']}) | Segment: {ai['performance_segment']}."
        )
        intent = "executive_summary"

    return {
        "intent": intent,
        "employee_id": emp["id"],
        "report_id": report["report_id"],
        "reply": reply,
        "suggested_followups": [
            "Show daily & weekly breakdown",
            "Show monthly & yearly report",
            "Check burnout risk & anomalies",
            "Give coaching recommendations",
        ],
    }
