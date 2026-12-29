from datetime import datetime, timezone
from email.message import EmailMessage
import re
import smtplib
from typing import Any, Literal, Optional
from pydantic import BaseModel, Field

from app.automation.pms_agent import (
    RuleEvalEmployee,
    RuleEvalRequest,
    SprintRebalanceRequest,
    evaluate_automation_rules,
    rebalance_sprint,
)
from app.config import settings


# --- Pydantic Schemas ---

class AutoReplyMailRequest(BaseModel):
    from_email: str
    sender_name: str = "Team Member"
    subject: str
    body: str
    context: dict[str, Any] = Field(
        default_factory=dict,
        description="Optional Laravel context: project_name, status, leave_balance, manager_name, deadline, etc.",
    )
    auto_send: bool = Field(
        default=False,
        description="If true and SMTP is configured, sends the reply automatically via SMTP.",
    )


class SmartSendMailRequest(BaseModel):
    to_email: str
    recipient_name: str = "Team Member"
    template: Literal[
        "burnout_alert_manager",
        "overdue_task_reminder",
        "weekly_performance_report",
        "sprint_rebalance_notice",
        "project_slip_warning",
        "standup_digest_email",
        "custom",
    ]
    data: dict[str, Any] = Field(default_factory=dict)
    custom_subject: Optional[str] = None
    custom_body: Optional[str] = None
    send_now: bool = False


class AutonomousWorkflowRequest(BaseModel):
    sprint_name: str = "Active Sprint"
    manager_email: Optional[str] = None
    manager_name: str = "Project Manager"
    employees: list[RuleEvalEmployee] = Field(default_factory=list)
    rebalance_payload: Optional[SprintRebalanceRequest] = None
    auto_send_emails: bool = False


class MeetingNotesRequest(BaseModel):
    meeting_title: str = "Project Sync"
    transcript: str
    default_assignee: str = "Unassigned"


class LeaveEvaluationRequest(BaseModel):
    employee_id: str
    employee_name: str
    employee_email: Optional[str] = None
    leave_type: str = "Casual Leave"
    days_requested: float = Field(gt=0)
    remaining_leave_balance: float = Field(ge=0)
    critical_tasks_due_during_leave: int = Field(default=0, ge=0)
    team_members_already_on_leave_pct: float = Field(default=0.0, ge=0, le=100)
    employee_burnout_risk_pct: float = Field(default=25.0, ge=0, le=100)
    auto_send_decision_email: bool = False


# --- SMTP Delivery Helper ---

def send_smtp_email(to_email: str, subject: str, body_text: str) -> dict[str, Any]:
    if not settings.SMTP_HOST or not settings.SMTP_USER or not settings.SMTP_PASSWORD:
        return {
            "sent": False,
            "mode": "dry_run",
            "reason": "SMTP credentials not configured in .env (SMTP_HOST, SMTP_USER, SMTP_PASSWORD). Email drafted safely without sending.",
        }

    msg = EmailMessage()
    msg["From"] = settings.SMTP_FROM_EMAIL or settings.SMTP_USER
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body_text)

    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as server:
            if settings.SMTP_USE_TLS:
                server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)
        return {"sent": True, "mode": "smtp_live", "reason": f"Delivered to {to_email} via {settings.SMTP_HOST}"}
    except Exception as exc:
        return {"sent": False, "mode": "smtp_error", "reason": str(exc)}


# --- 1. AI Email Auto-Reply ---

def process_auto_reply(req: AutoReplyMailRequest) -> dict[str, Any]:
    combined = f"{req.subject} {req.body}".lower()

    # Intent classification
    if any(k in combined for k in ("leave", "vacation", "sick", "pto", "day off", "time off")):
        intent = "leave_request"
        confidence = 0.94
    elif any(k in combined for k in ("extend", "extension", "delay", "deadline", "reschedule", "push back")):
        intent = "deadline_extension"
        confidence = 0.92
    elif any(k in combined for k in ("blocked", "blocker", "stuck", "bug", "crash", "urgent", "broken", "issue")):
        intent = "blocker_escalation"
        confidence = 0.93
    elif any(k in combined for k in ("status", "progress", "update", "report", "milestone", "completion")):
        intent = "project_status_inquiry"
        confidence = 0.91
    elif any(k in combined for k in ("late", "traffic", "login", "shift", "early logout")):
        intent = "late_login_explanation"
        confidence = 0.90
    elif any(k in combined for k in ("meeting", "call", "sync", "1:1", "schedule")):
        intent = "meeting_request"
        confidence = 0.89
    else:
        intent = "general_support"
        confidence = 0.78

    # Urgency & sentiment
    if any(k in combined for k in ("urgent", "asap", "critical", "immediately", "broken", "production")):
        urgency = "critical"
        sentiment = "urgent"
    elif any(k in combined for k in ("delay", "stuck", "sorry", "behind", "overdue")):
        urgency = "high"
        sentiment = "concerned"
    elif any(k in combined for k in ("thanks", "great", "completed", "done", "happy")):
        urgency = "low"
        sentiment = "positive"
    else:
        urgency = "normal"
        sentiment = "neutral"

    ctx = req.context
    reply_subject = req.subject if req.subject.lower().startswith("re:") else f"Re: {req.subject}"

    if intent == "leave_request":
        bal = ctx.get("leave_balance", "your available")
        mgr = ctx.get("manager_name", "your manager")
        reply_body = (
            f"Hi {req.sender_name},\n\n"
            f"Thank you for notifying us about your leave request. We have logged it in the Project Management System "
            f"(current leave balance: {bal}) and routed it to {mgr} for confirmation.\n\n"
            f"If you have any active tasks due during this period, please add a quick handover note in the PMS so we can keep the sprint on track.\n\n"
            f"Best regards,\nAI Project Management Assistant"
        )
        recommended_action = "create_leave_request_in_laravel"
    elif intent == "deadline_extension":
        proj = ctx.get("project_name", "the project")
        dl = ctx.get("deadline", "the current target date")
        reply_body = (
            f"Hi {req.sender_name},\n\n"
            f"We received your deadline extension request regarding {proj} (currently scheduled for {dl}).\n"
            f"Our AI Sprint Rebalancer is reviewing workload capacity and milestone impact, and your manager has been notified to approve a revised timeline or reassign supporting tasks.\n\n"
            f"Best regards,\nAI Project Management Assistant"
        )
        recommended_action = "trigger_sprint_rebalance_and_notify_pm"
    elif intent == "blocker_escalation":
        proj = ctx.get("project_name", "your active sprint")
        reply_body = (
            f"Hi {req.sender_name},\n\n"
            f"Your blocker report for {proj} has been flagged as {urgency.upper()} priority and escalated to the engineering lead.\n"
            f"Please attach any error logs or task IDs in the PMS ticket so we can unblock you immediately.\n\n"
            f"Best regards,\nAI Project Management Assistant"
        )
        recommended_action = "escalate_blocker_ticket"
    elif intent == "project_status_inquiry":
        proj = ctx.get("project_name", "the project")
        pct = ctx.get("completion_pct", "latest tracked")
        health = ctx.get("health_status", "on track")
        reply_body = (
            f"Hi {req.sender_name},\n\n"
            f"Here is the latest automated status for {proj}:\n"
            f"• Completion: {pct}%\n"
            f"• AI Health Status: {health}\n\n"
            f"A full Daily/Weekly/Monthly AI report is available inside the Laravel PMS dashboard.\n\n"
            f"Best regards,\nAI Project Management Assistant"
        )
        recommended_action = "attach_latest_project_health_report"
    elif intent == "late_login_explanation":
        reply_body = (
            f"Hi {req.sender_name},\n\n"
            f"Thanks for the heads-up. Your attendance note has been attached to today's log in the PMS.\n\n"
            f"Best regards,\nAI Project Management Assistant"
        )
        recommended_action = "append_attendance_note"
    elif intent == "meeting_request":
        reply_body = (
            f"Hi {req.sender_name},\n\n"
            f"We have logged your meeting request. Please share your preferred 2 time slots and agenda items so we can lock in the calendar invite.\n\n"
            f"Best regards,\nAI Project Management Assistant"
        )
        recommended_action = "create_meeting_invite"
    else:
        reply_body = (
            f"Hi {req.sender_name},\n\n"
            f"Thank you for reaching out. Your message has been logged in our Project Management System and routed to the appropriate owner for follow-up.\n\n"
            f"Best regards,\nAI Project Management Assistant"
        )
        recommended_action = "log_general_ticket"

    delivery = (
        send_smtp_email(req.from_email, reply_subject, reply_body)
        if req.auto_send
        else {"sent": False, "mode": "draft_only", "reason": "auto_send=false"}
    )

    return {
        "detected_intent": intent,
        "confidence": confidence,
        "urgency": urgency,
        "sentiment": sentiment,
        "recommended_laravel_action": recommended_action,
        "reply_to": req.from_email,
        "reply_subject": reply_subject,
        "reply_body": reply_body,
        "delivery": delivery,
    }


# --- 2. AI Smart Auto-Send Mailer ---

def build_and_send_smart_email(req: SmartSendMailRequest) -> dict[str, Any]:
    d = req.data
    name = req.recipient_name

    if req.template == "burnout_alert_manager":
        emp = d.get("employee_name", "An employee")
        risk = d.get("burnout_risk_pct", 75)
        ot = d.get("overtime_hours", 0)
        subject = f"[AI Alert] High Burnout Risk Detected — {emp} ({risk}%)"
        body = (
            f"Hi {name},\n\n"
            f"Our TensorFlow Burnout Risk model flagged {emp} at {risk}% burnout risk ({ot}h overtime).\n"
            f"Recommended actions:\n"
            f"1. Rebalance pending/overdue tasks using the AI Sprint Rebalancer.\n"
            f"2. Cap overtime hours for the next 5 working days.\n"
            f"3. Schedule a supportive 1:1 check-in.\n\n"
            f"— Laravel Workforce AI Engine"
        )
    elif req.template == "overdue_task_reminder":
        tasks = d.get("overdue_tasks", [])
        lines = "\n".join([f"• {t}" for t in tasks]) if tasks else "• Check your overdue queue in the PMS."
        subject = f"[Action Required] {len(tasks) or 'Overdue'} Task Reminder"
        body = (
            f"Hi {name},\n\n"
            f"The following task(s) are currently past due:\n{lines}\n\n"
            f"Please update status or request a deadline rebalance in the Project Management System.\n\n"
            f"— Laravel Workforce AI Engine"
        )
    elif req.template == "weekly_performance_report":
        score = d.get("productivity_score", 0)
        att = d.get("attendance_rate_pct", 0)
        forecast = d.get("forecast_next_week", 0)
        subject = f"Weekly AI Productivity Report — Score {score}/100"
        body = (
            f"Hi {name},\n\n"
            f"Here is your automated weekly summary:\n"
            f"• Productivity Score: {score}/100\n"
            f"• Attendance Rate: {att}%\n"
            f"• TensorFlow Next-Week Forecast: {forecast}/100\n\n"
            f"Keep up the great work!\n— Laravel Workforce AI Engine"
        )
    elif req.template == "sprint_rebalance_notice":
        task_title = d.get("task_title", "Assigned Task")
        from_emp = d.get("from_employee_name", "team member")
        subject = f"[Sprint Rebalance] Task Reassigned: {task_title}"
        body = (
            f"Hi {name},\n\n"
            f"To balance sprint workload and protect deadlines, '{task_title}' has been reassigned to you from {from_emp}.\n"
            f"Please review the task details in the Laravel PMS.\n\n"
            f"— Laravel Workforce AI Engine"
        )
    elif req.template == "project_slip_warning":
        proj = d.get("project_name", "Project")
        slip = d.get("predicted_slip_days", 1)
        health = d.get("health_score", 60)
        subject = f"[Project Risk] {proj} Projected to Slip by {slip} Day(s)"
        body = (
            f"Hi {name},\n\n"
            f"AI Project Health dropped to {health}/100 for {proj} with an estimated {slip}-day schedule slip.\n"
            f"Review bottlenecks and rebalance tasks in the PMS immediately.\n\n"
            f"— Laravel Workforce AI Engine"
        )
    elif req.template == "standup_digest_email":
        subject = d.get("subject", "Daily AI Standup Digest")
        body = d.get("digest_markdown", f"Hi {name},\n\nDaily standup digest is ready in your PMS.")
    else:
        subject = req.custom_subject or "Notification from AI Project Management Engine"
        body = req.custom_body or f"Hi {name},\n\nAutomated notification from your AI Engine."

    delivery = (
        send_smtp_email(req.to_email, subject, body)
        if req.send_now
        else {"sent": False, "mode": "draft_only", "reason": "send_now=false"}
    )

    return {
        "to_email": req.to_email,
        "template": req.template,
        "subject": subject,
        "body": body,
        "delivery": delivery,
    }


# --- 3. Autonomous Multi-Step Workflow Runner ---

def run_autonomous_workflow(req: AutonomousWorkflowRequest) -> dict[str, Any]:
    rules_result = evaluate_automation_rules(RuleEvalRequest(employees=req.employees))
    rebalance_result = rebalance_sprint(req.rebalance_payload) if req.rebalance_payload else None

    emails_generated = []
    if req.manager_email:
        for act in rules_result["actions"]:
            if act["rule"] == "burnout_critical":
                em = build_and_send_smart_email(
                    SmartSendMailRequest(
                        to_email=req.manager_email,
                        recipient_name=req.manager_name,
                        template="burnout_alert_manager",
                        data={"employee_name": act["employee_name"], "burnout_risk_pct": "70+"},
                        send_now=req.auto_send_emails,
                    )
                )
                emails_generated.append(em)

    return {
        "workflow_run_at": datetime.now(timezone.utc).isoformat(),
        "sprint_name": req.sprint_name,
        "rules_triggered": rules_result["triggered_count"],
        "rule_actions": rules_result["actions"],
        "sprint_rebalance": rebalance_result,
        "emails_processed": len(emails_generated),
        "emails": emails_generated,
    }


# --- 4. AI Meeting Action-Item Extractor ---

def extract_meeting_actions(req: MeetingNotesRequest) -> dict[str, Any]:
    lines = [ln.strip() for ln in req.transcript.splitlines() if ln.strip()]
    tasks = []
    decisions = []
    blockers = []

    for ln in lines:
        low = ln.lower()
        if any(k in low for k in ("blocker", "blocked", "stuck", "risk", "issue:")):
            blockers.append(ln)
        elif any(k in low for k in ("decided", "decision:", "approved", "agreed")):
            decisions.append(ln)
        elif any(k in low for k in ("action:", "todo", "will ", "needs to ", "assigned to", "@")):
            # Try to extract @Name or "Name will ..."
            m_at = re.search(r"@([A-Za-z0-9_]+)", ln)
            m_will = re.match(r"^[-*]?\s*([A-Z][a-z]+)\s+(?:will|to|needs to)\s+(.*)", ln)
            if m_at:
                assignee = m_at.group(1)
                title = ln
            elif m_will:
                assignee = m_will.group(1)
                title = m_will.group(2)
            else:
                assignee = req.default_assignee
                title = re.sub(r"^(action:|todo:)\s*", "", ln, flags=re.I)

            priority = "high" if any(k in low for k in ("urgent", "asap", "critical", "tomorrow", "today")) else "medium"
            tasks.append({"title": title.strip(" -*"), "assignee": assignee, "priority": priority})

    return {
        "meeting_title": req.meeting_title,
        "extracted_tasks_count": len(tasks),
        "tasks": tasks,
        "decisions": decisions,
        "blockers": blockers,
    }


# --- 5. AI Leave Approval Advisor ---

def evaluate_leave_request(req: LeaveEvaluationRequest) -> dict[str, Any]:
    if req.days_requested > req.remaining_leave_balance:
        decision = "manager_review"
        reason = f"Requested {req.days_requested} day(s) exceeds remaining balance ({req.remaining_leave_balance})."
    elif req.employee_burnout_risk_pct >= 65.0 and req.critical_tasks_due_during_leave == 0:
        decision = "auto_approve"
        reason = f"High burnout risk ({req.employee_burnout_risk_pct}%) with zero critical tasks due; rest strongly recommended."
    elif req.critical_tasks_due_during_leave > 0 or req.team_members_already_on_leave_pct >= 30.0:
        decision = "approve_with_handover"
        reason = f"{req.critical_tasks_due_during_leave} critical task(s) due or {req.team_members_already_on_leave_pct}% team already on leave; require task handover."
    else:
        decision = "auto_approve"
        reason = "Sufficient leave balance, low team overlap, and zero critical deadline conflicts."

    subject = f"Leave Request Update ({req.leave_type}) — {decision.replace('_', ' ').title()}"
    body = (
        f"Hi {req.employee_name},\n\n"
        f"Your {req.leave_type} request for {req.days_requested} day(s) has been evaluated by the AI Workforce Engine.\n"
        f"Recommendation: {decision.replace('_', ' ').upper()}\n"
        f"Notes: {reason}\n\n"
        f"— Laravel Workforce AI Engine"
    )

    delivery = (
        send_smtp_email(req.employee_email, subject, body)
        if req.auto_send_decision_email and req.employee_email
        else {"sent": False, "mode": "draft_only", "reason": "auto_send_decision_email=false or no email provided"}
    )

    return {
        "employee_id": req.employee_id,
        "decision": decision,
        "reason": reason,
        "email_subject": subject,
        "email_body": body,
        "delivery": delivery,
    }
