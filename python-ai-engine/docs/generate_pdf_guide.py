"""
Generates a complete, styled executive & developer PDF guide:
  e:/AI-engine-Project/Laravel_AI_Engine_Complete_Guide.pdf
"""
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

OUT_PDF = Path(__file__).resolve().parent.parent.parent / "Laravel_AI_Engine_Complete_Guide.pdf"

DARK_NAVY = colors.HexColor("#0F172A")
INDIGO = colors.HexColor("#4F46E5")
CYAN = colors.HexColor("#0891B2")
SLATE = colors.HexColor("#334155")
MUTED = colors.HexColor("#64748B")
LIGHT_BG = colors.HexColor("#F1F5F9")
CODE_BG = colors.HexColor("#0B1120")
CODE_TEXT = colors.HexColor("#E2E8F0")
BORDER = colors.HexColor("#CBD5E1")
SUCCESS = colors.HexColor("#059669")


def build_styles():
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            "CoverTitle",
            fontName="Helvetica-Bold",
            fontSize=24,
            leading=30,
            textColor=colors.white,
            alignment=TA_LEFT,
        )
    )
    styles.add(
        ParagraphStyle(
            "CoverSub",
            fontName="Helvetica",
            fontSize=11.5,
            leading=16,
            textColor=colors.HexColor("#CBD5E1"),
            alignment=TA_LEFT,
        )
    )
    styles.add(
        ParagraphStyle(
            "H1",
            fontName="Helvetica-Bold",
            fontSize=15,
            leading=20,
            textColor=DARK_NAVY,
            spaceBefore=14,
            spaceAfter=6,
        )
    )
    styles.add(
        ParagraphStyle(
            "H2",
            fontName="Helvetica-Bold",
            fontSize=11.5,
            leading=15,
            textColor=INDIGO,
            spaceBefore=10,
            spaceAfter=4,
        )
    )
    styles.add(
        ParagraphStyle(
            "Body",
            fontName="Helvetica",
            fontSize=9.5,
            leading=14,
            textColor=SLATE,
            spaceAfter=6,
        )
    )
    styles.add(
        ParagraphStyle(
            "BulletItem",
            fontName="Helvetica",
            fontSize=9.3,
            leading=13.5,
            textColor=SLATE,
            leftIndent=14,
            bulletIndent=5,
            spaceAfter=3.5,
        )
    )
    styles.add(
        ParagraphStyle(
            "CodeBlock",
            fontName="Courier",
            fontSize=7.8,
            leading=10.5,
            textColor=CODE_TEXT,
            backColor=CODE_BG,
            leftIndent=6,
            rightIndent=6,
            spaceBefore=4,
            spaceAfter=8,
        )
    )
    styles.add(
        ParagraphStyle(
            "TableCell",
            fontName="Helvetica",
            fontSize=8.3,
            leading=11.5,
            textColor=DARK_NAVY,
        )
    )
    styles.add(
        ParagraphStyle(
            "TableHeader",
            fontName="Helvetica-Bold",
            fontSize=8.5,
            leading=11.5,
            textColor=colors.white,
        )
    )
    return styles


def code_box(code: str, styles) -> Table:
    pre = Preformatted(code.strip("\n"), styles["CodeBlock"])
    t = Table([[pre]], colWidths=[174 * mm])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), CODE_BG),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("BOX", (0, 0), (-1, -1), 0.6, INDIGO),
            ]
        )
    )
    return t


def styled_table(headers: list[str], rows: list[list[str]], col_widths: list[float], styles) -> Table:
    data = [[Paragraph(h, styles["TableHeader"]) for h in headers]]
    for r in rows:
        data.append([Paragraph(str(c), styles["TableCell"]) for c in r])
    t = Table(data, colWidths=col_widths, repeatRows=1)
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), DARK_NAVY),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
                ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    return t


def on_page(canvas, doc):
    canvas.saveState()
    w, h = A4
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(18 * mm, 12 * mm, "Laravel + Python Workforce AI Engine — Complete Integration & Architecture Guide")
    canvas.drawRightString(w - 18 * mm, 12 * mm, f"Page {doc.page}")
    canvas.restoreState()


def generate_pdf():
    styles = build_styles()
    doc = SimpleDocTemplate(
        str(OUT_PDF),
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=20 * mm,
        title="Laravel + Python Workforce AI Engine Complete Guide",
    )

    story = []

    # --- COVER BANNER ---
    cover = Table(
        [
            [Paragraph("Workforce & Project Management AI Engine", styles["CoverTitle"])],
            [Spacer(1, 4)],
            [
                Paragraph(
                    "Complete Architecture, Neural Networks, PMS Automations, Auto-Mail Agent, "
                    "and Bidirectional Laravel + MySQL API Integration Guide",
                    styles["CoverSub"],
                )
            ],
            [Spacer(1, 8)],
            [
                Paragraph(
                    "Stack: Python 3.10 • FastAPI • TensorFlow 2.18 / Keras • OpenCV • NumPy • Pandas • scikit-learn • Redis • Laravel PHP",
                    styles["CoverSub"],
                )
            ],
        ],
        colWidths=[174 * mm],
    )
    cover.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), DARK_NAVY),
                ("TOPPADDING", (0, 0), (-1, -1), 16),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 16),
                ("LEFTPADDING", (0, 0), (-1, -1), 16),
                ("RIGHTPADDING", (0, 0), (-1, -1), 16),
                ("LINEBELOW", (0, -1), (-1, -1), 3, INDIGO),
            ]
        )
    )
    story.append(cover)
    story.append(Spacer(1, 10))

    # --- 1. SYSTEM ARCHITECTURE ---
    story.append(Paragraph("1. How the Entire System Works (End-to-End Architecture)", styles["H1"]))
    story.append(
        Paragraph(
            "Your existing <b>Laravel + MySQL</b> application remains the single source of truth for employees, "
            "projects, attendance logs, tasks, leave requests, and emails. The <b>Python AI Engine</b> runs as an "
            "independent microservice at <b>http://127.0.0.1:8000</b>. Laravel sends JSON payloads (or check-in photos) "
            "to the AI Engine over REST HTTP APIs; the AI Engine executes NumPy/Pandas analytics, TensorFlow deep neural "
            "networks, OpenCV vision checks, and autonomous decision agents, then returns structured JSON reports and "
            "executable actions back to Laravel synchronously (HTTP response) or asynchronously (HMAC-signed webhook callback).",
            styles["Body"],
        )
    )

    flow_box = code_box(
        """
[ Laravel + MySQL PMS ]  ----(1) POST /api/v1/analyze (X-API-Key / Bearer)---->  [ Python FastAPI AI Engine ]
   (Source of Truth)                                                                |-- NumPy / Pandas (Daily/Weekly/Monthly/Yearly)
                                                                                    |-- TensorFlow Keras (3 Mass-Trained Neural Nets)
                                                                                    |-- OpenCV (Check-in Face & Photo Quality)
                                                                                    |-- 6 PMS Automations + 5 Auto-Mail Agents
                                                                                    |-- 6 Enterprise AI Suite Modules
                                                                                    |-- Redis (Sessions, Report Cache, Chat Memory)
[ Laravel + MySQL PMS ]  <---(2) Instant JSON Report OR HMAC Webhook Callback---  [ Admin Ops Dashboard (Accuracy & Failure Logs) ]
        """,
        styles,
    )
    story.append(flow_box)

    story.append(Paragraph("Core Components & File Map", styles["H2"]))
    story.append(
        styled_table(
            ["Module / File", "Responsibility"],
            [
                ["app/main.py", "FastAPI server, HTTP telemetry middleware, Auth (X-API-Key & Redis Bearer), all 25+ REST endpoints"],
                ["app/analytics/attendance.py & productivity.py", "All Attendance & Productivity KPIs (present/absent/half/leave, late/early, hours, quality, efficiency, deadlines, daily trend)"],
                ["app/analytics/period_engine.py", "Automatic Daily, Weekly, Monthly, and Yearly rollup engine"],
                ["app/ml/tf_models.py & training/train_mass_models.py", "3 deep TensorFlow/Keras neural networks mass-trained on 70,000 samples (saved_models/*.keras)"],
                ["app/ml/vision_opencv.py", "OpenCV Haar Cascade face detection, Laplacian blur score, and HSV lighting verification"],
                ["app/automation/pms_agent.py", "6 PMS Automations: Auto-Assign, Sprint Rebalance, Effort Estimator, Project Health, Standup Digest, Escalation Rules"],
                ["app/automation/mail_agent.py", "5 Auto-Mail & Agent modules: Email Auto-Reply, Smart SMTP Mailer, Autonomous Workflow, Meeting Extractor, Leave Advisor"],
                ["app/automation/enterprise_agent.py", "6 Enterprise modules: Performance Appraisal, Retention Risk, SLA Guard, Budget/CPI Forecaster, Skill-Gap, Cron Scheduler"],
                ["app/telemetry.py & app/static/index.html", "AI Operations Dashboard (http://127.0.0.1:8000/): Model Accuracy %, Success Rate %, Failures, Live Logs, Mass Training & Chat Bot"],
                ["laravel-integration/AIEngineService.php", "Drop-in Laravel HTTP service class with 16 ready-to-call PHP methods"],
            ],
            [58 * mm, 116 * mm],
            styles,
        )
    )

    # --- 2. NEURAL NETWORKS & ACCURACY ---
    story.append(Spacer(1, 6))
    story.append(Paragraph("2. Mass-Trained TensorFlow Neural Networks (70,000 Samples)", styles["H1"]))
    story.append(
        Paragraph(
            "The AI Engine ships with three deep TensorFlow 2.18 / Keras neural networks trained on <b>50,000</b> labeled "
            "workforce records and <b>20,000</b> normal baseline records (80/20 train/validation split, BatchNormalization, "
            "Dropout, Adam optimizer, EarlyStopping). Overall model accuracy is <b>97.29%</b> and can be retrained anytime "
            "from the Admin Dashboard or by uploading real CSV exports from your Laravel MySQL database.",
            styles["Body"],
        )
    )
    story.append(
        styled_table(
            ["Neural Model", "Architecture", "Training Samples", "Val MAE", "Accuracy %", "Outputs"],
            [
                ["burnout_risk_model.keras", "8 -> 64 -> BN -> Drop -> 32 -> 16 -> 1", "50,000", "0.0207", "97.93%", "Burnout Risk % (0-100) + Level"],
                ["productivity_forecast_model.keras", "8 -> 64 -> BN -> Drop -> 32 -> 16 -> 5", "50,000", "0.0217", "97.83%", "Next Day, Week, Month, Year Score + Deadline Prob %"],
                ["anomaly_autoencoder.keras", "6 -> 16 -> 8 -> 3 -> 8 -> 16 -> 6", "20,000", "0.0398", "96.02%", "Reconstruction RMSE Anomaly Score & Flag"],
            ],
            [38 * mm, 36 * mm, 22 * mm, 17 * mm, 19 * mm, 42 * mm],
            styles,
        )
    )

    story.append(PageBreak())

    # --- 3. AUTHENTICATION & LARAVEL SETUP ---
    story.append(Paragraph("3. Step-by-Step: Connecting Laravel to the AI Engine", styles["H1"]))
    story.append(Paragraph("Step 1 — Configure Environment Variables", styles["H2"]))
    story.append(
        Paragraph(
            "Add the AI Engine URL and shared secret keys to your Laravel <b>.env</b> file (matching <b>python-ai-engine/.env</b>):",
            styles["Body"],
        )
    )
    story.append(
        code_box(
            """
# In Laravel .env
AI_ENGINE_URL=http://127.0.0.1:8000
AI_ENGINE_API_KEY=laravel_ai_secret_key_change_me
AI_ENGINE_CALLBACK_SECRET=laravel_webhook_hmac_secret_change_me
            """,
            styles,
        )
    )

    story.append(Paragraph("Step 2 — Authentication Options (API Key or Redis Session Token)", styles["H2"]))
    story.append(
        Paragraph(
            "Every <b>/api/v1/*</b> endpoint accepts either: (A) Direct server-to-server header <b>X-API-Key: &lt;LARAVEL_API_KEY&gt;</b> "
            "(recommended for Laravel backend jobs/controllers), OR (B) Short-lived Redis session tokens via "
            "<b>POST /api/v1/sessions</b> returning <b>Authorization: Bearer sess_...</b> (ideal for per-user chat widgets).",
            styles["Body"],
        )
    )
    story.append(
        code_box(
            """
// Copy python-ai-engine/laravel-integration/AIEngineService.php -> app/Services/AIEngineService.php
// Then inject AIEngineService into any Laravel Controller, Job, or Artisan Command!
            """,
            styles,
        )
    )

    # --- 4. HOW LARAVEL SENDS DATA -> AI ENGINE ---
    story.append(Paragraph("4. How Laravel Sends Data to the AI Engine APIs", styles["H1"]))
    story.append(
        Paragraph(
            "Below is a complete Laravel Controller showing how to query your existing MySQL tables "
            "(<b>employees</b>, <b>attendance_logs</b>, <b>tasks</b>), format the JSON payload, and send it to "
            "<b>POST /api/v1/analyze</b> to get Daily, Weekly, Monthly, and Yearly AI reports in a single call.",
            styles["Body"],
        )
    )
    story.append(
        code_box(
            """
<?php
namespace App\\Http\\Controllers;

use App\\Models\\Employee;
use App\\Services\\AIEngineService;
use Illuminate\\Http\\Request;

class EmployeeAIController extends Controller
{
    public function analyze(Request $request, int $employeeId, AIEngineService $ai)
    {
        $emp = Employee::with(['attendanceLogs', 'tasks'])->findOrFail($employeeId);

        // 1. Format Employee from Laravel MySQL
        $employeePayload = [
            'id'                   => (string) $emp->id,
            'full_name'            => $emp->name,
            'email'                => $emp->email,
            'department'           => $emp->department ?? 'Engineering',
            'role'                 => $emp->role ?? 'employee',
            'daily_capacity_hours' => (float) ($emp->daily_hours ?? 8.0),
        ];

        // 2. Format Attendance Logs (Daily records from MySQL)
        $attendancePayload = $emp->attendanceLogs->map(fn ($row) => [
            'work_date'            => $row->work_date->format('Y-m-d'),
            'status'               => $row->status, // present|absent|half_day|leave|holiday|weekend
            'worked_hours'         => (float) $row->worked_hours,
            'is_late_login'        => (bool) $row->is_late_login,
            'late_minutes'         => (int) $row->late_minutes,
            'is_early_logout'      => (bool) $row->is_early_logout,
            'early_logout_minutes' => (int) $row->early_logout_minutes,
            'leave_type'           => $row->leave_type,
        ])->values()->all();

        // 3. Format Tasks from Laravel MySQL
        $tasksPayload = $emp->tasks->map(fn ($t) => [
            'id'              => (string) $t->id,
            'project_id'      => (string) $t->project_id,
            'title'           => $t->title,
            'priority'        => $t->priority ?? 'medium',
            'status'          => $t->status, // pending|in_progress|completed|overdue|cancelled
            'estimated_hours' => (float) $t->estimated_hours,
            'actual_hours'    => (float) $t->actual_hours,
            'quality_score'   => $t->quality_score ? (float) $t->quality_score : null,
            'due_date'        => $t->due_date->toIso8601String(),
            'completed_at'    => $t->completed_at?->toIso8601String(),
        ])->values()->all();

        // 4. Send to Python AI Engine & Receive Full Daily/Weekly/Monthly/Yearly Report
        $report = $ai->analyzeEmployee(
            employee: $employeePayload,
            attendanceLogs: $attendancePayload,
            tasks: $tasksPayload,
            periods: ['daily', 'weekly', 'monthly', 'yearly'],
            callbackUrl: url('/api/webhooks/ai-report') // Optional async callback
        );

        return response()->json($report);
    }
}
            """,
            styles,
        )
    )

    story.append(PageBreak())

    # --- 5. HOW LARAVEL RECEIVES AI DATA & WEBHOOKS ---
    story.append(Paragraph("5. How Laravel Receives AI Data & Reports Back", styles["H1"]))
    story.append(Paragraph("Method A — Synchronous JSON Response (Immediate)", styles["H2"]))
    story.append(
        Paragraph(
            "When Laravel calls <b>$ai-&gt;analyzeEmployee(...)</b>, the Python AI Engine responds immediately with the "
            "complete JSON report structure shown below. You can render it straight into Blade/Inertia/Vue/React views or "
            "save a snapshot into a Laravel MySQL <b>ai_reports</b> table.",
            styles["Body"],
        )
    )
    story.append(
        code_box(
            """
{
  "report_id": "rep_93ab4d22e4a7492d",
  "generated_at": "2026-12-29T06:35:00+00:00",
  "employee": { "id": "101", "full_name": "Arjun Menon", "department": "Engineering" },
  "overall_attendance": {
    "total_working_days": 42, "present_days": 38, "absent_days": 1, "half_days": 2, "leave_days": 1,
    "late_login_count": 6, "early_logout_count": 3, "total_working_hours": 341.2,
    "average_daily_working_hours": 8.53, "attendance_rate_pct": 92.86, "punctuality_score": 87.6
  },
  "overall_productivity": {
    "average_daily_productivity": 86.2, "period_productivity_score": 88.41,
    "total_tasks_completed": 20, "pending_tasks": 3, "overdue_tasks": 2,
    "task_quality": 90.4, "time_efficiency": 92.1, "deadline_performance": 90.9,
    "daily_productivity_change": 3.4, "trend_direction": "improving", "focus_index": 74.5
  },
  "daily_reports":   [ /* One bucket per YYYY-MM-DD */ ],
  "weekly_reports":  [ /* One bucket per YYYY-Www   */ ],
  "monthly_reports": [ /* One bucket per YYYY-MM    */ ],
  "yearly_reports":  [ /* One bucket per YYYY       */ ],
  "ai_predictions": {
    "engine": "tensorflow-keras-mass-trained",
    "burnout_risk_pct": 23.41, "burnout_level": "low",
    "forecast_next_day_score": 85.1, "forecast_next_week_score": 84.4,
    "forecast_next_month_score": 83.55, "forecast_next_year_score": 82.11,
    "deadline_hit_probability_pct": 89.2, "anomaly_score": 3.77, "anomaly_detected": false,
    "performance_segment": "Star Performer", "recommendations": [ ... ]
  }
}
            """,
            styles,
        )
    )

    story.append(Paragraph("Method B — Asynchronous HMAC-Signed Webhook Callback (Recommended for Queues)", styles["H2"]))
    story.append(
        Paragraph(
            "If you pass <b>callback_url</b> (e.g. <b>https://your-laravel.app/api/webhooks/ai-report</b>), the AI Engine "
            "POSTs the finished report back to Laravel with an <b>X-AI-Engine-Signature</b> (HMAC-SHA256). Verify the "
            "signature in Laravel before storing the report in MySQL:",
            styles["Body"],
        )
    )
    story.append(
        code_box(
            """
// routes/api.php
Route::post('/webhooks/ai-report', [AIWebhookController::class, 'handle']);

// app/Http/Controllers/AIWebhookController.php
public function handle(Request $request)
{
    $secret   = env('AI_ENGINE_CALLBACK_SECRET');
    $expected = hash_hmac('sha256', $request->getContent(), $secret);
    $actual   = $request->header('X-AI-Engine-Signature', '');

    if (!hash_equals($expected, $actual)) {
        return response()->json(['error' => 'Invalid AI signature'], 401);
    }

    $report = $request->all();
    // Save to MySQL table `ai_reports` or trigger Laravel notifications/events
    \\App\\Models\\AiReport::updateOrCreate(
        ['report_id' => $report['report_id']],
        ['employee_id' => $report['employee']['id'], 'payload' => $report]
    );

    return response()->json(['received' => true]);
}
            """,
            styles,
        )
    )

    story.append(Paragraph("Using Automations, Auto-Mail & OpenCV from Laravel", styles["H2"]))
    story.append(
        code_box(
            """
// 1. Auto-assign a newly created task to the best employee
$decision = $ai->autoAssignTask($taskArray, $candidateEmployees);
$task->update(['assigned_to' => $decision['recommended_employee_id']]);

// 2. Auto-reply to an incoming employee/client email (draft or live SMTP send)
$reply = $ai->autoReplyEmail([
    'from_email'  => $email->from,
    'sender_name' => $email->sender_name,
    'subject'     => $email->subject,
    'body'        => $email->body,
    'context'     => ['project_name' => 'ERP v3', 'leave_balance' => '8 days'],
    'auto_send'   => true, // sends via SMTP configured in python-ai-engine/.env
]);

// 3. Verify employee check-in selfie with OpenCV face + clarity check
$check = $ai->verifyCheckInPhoto(storage_path('app/checkins/selfie.jpg'));
if (!$check['verified']) { return back()->withErrors($check['notes']); }
            """,
            styles,
        )
    )

    story.append(PageBreak())

    # --- 6. COMPLETE API REFERENCE ---
    story.append(Paragraph("6. Complete AI Engine API Reference (25+ Endpoints)", styles["H1"]))
    story.append(
        Paragraph(
            "All endpoints are live at <b>http://127.0.0.1:8000</b> and interactively documented in Swagger UI at "
            "<b>http://127.0.0.1:8000/docs</b>. Pass header <b>X-API-Key: laravel_ai_secret_key_change_me</b>.",
            styles["Body"],
        )
    )
    story.append(
        styled_table(
            ["Category", "Method & Endpoint", "Laravel Method / Purpose"],
            [
                ["Core Analytics", "POST /api/v1/analyze", "analyzeEmployee() — Daily, Weekly, Monthly, Yearly + TF Neural Predictions"],
                ["Core Analytics", "POST /api/v1/analyze/team", "Batch team analysis + org averages + optional callback_url"],
                ["Core Analytics", "GET /api/v1/reports/{report_id}", "Fetch cached report from Redis/memory"],
                ["Auth / Session", "POST /api/v1/sessions", "Exchange API key for Redis-backed Bearer session token"],
                ["OpenCV Vision", "POST /api/v1/vision/verify-checkin", "verifyCheckInPhoto() — Face detection, blur & brightness check"],
                ["AI Chat Bot", "POST /api/v1/chat", "chat() — Natural-language Q&A on employee reports & AI Ops health"],
                ["PMS Automation", "POST /api/v1/automation/assign-task", "autoAssignTask() — Optimal employee assignment + predicted hours"],
                ["PMS Automation", "POST /api/v1/automation/rebalance-sprint", "rebalanceSprint() — Move tasks off overloaded/high-burnout staff"],
                ["PMS Automation", "POST /api/v1/automation/estimate-task", "estimateTask() — Realistic effort hours, risk buffer & due date"],
                ["PMS Automation", "POST /api/v1/automation/project-health", "evaluateProjectHealth() — Project health 0-100 + predicted slip days"],
                ["PMS Automation", "POST /api/v1/automation/standup-digest", "generateStandupDigest() — Automated Daily Standup Markdown digest"],
                ["PMS Automation", "POST /api/v1/automation/evaluate-rules", "evaluateAutomationRules() — Burnout, overload & overdue escalations"],
                ["Auto-Mail", "POST /api/v1/mail/auto-reply", "autoReplyEmail() — Classify intent/urgency, draft & SMTP-send reply"],
                ["Auto-Mail", "POST /api/v1/mail/send-smart", "sendSmartEmail() — 6 smart templates (burnout, overdue, reports, etc.)"],
                ["Autonomous Agent", "POST /api/v1/agent/run-workflow", "runAutonomousWorkflow() — Multi-step rules + rebalance + emails"],
                ["Autonomous Agent", "POST /api/v1/agent/extract-meeting-actions", "extractMeetingActions() — Extract tasks, decisions & blockers"],
                ["Autonomous Agent", "POST /api/v1/agent/evaluate-leave", "evaluateLeaveRequest() — Auto-approve/handover advice + reply email"],
                ["Enterprise AI", "POST /api/v1/enterprise/appraisal", "generateAppraisal() — 1-5 rating, tier, increment band & HR summary"],
                ["Enterprise AI", "POST /api/v1/enterprise/retention-plan", "evaluateRetentionRisk() — Flight risk % + HR retention actions"],
                ["Enterprise AI", "POST /api/v1/enterprise/sla-guard", "evaluateSlaGuard() — SLA breach %, penalty $ exposure & client draft"],
                ["Enterprise AI", "POST /api/v1/enterprise/budget-forecast", "forecastProjectBudget() — CPI, projected final cost & margin plan"],
                ["Enterprise AI", "POST /api/v1/enterprise/skill-gap", "analyzeSkillGaps() — Missing skills & bus-factor-1 risk report"],
                ["Enterprise AI", "GET/POST /api/v1/enterprise/schedules", "List, add & trigger recurring cron AI jobs"],
                ["Admin & Ops", "GET /api/v1/admin/telemetry", "Overall model accuracy %, API success rate %, failures & latency"],
                ["Admin & Ops", "GET/DELETE /api/v1/admin/logs", "Filterable live AI execution & failure logs (ALL/FAILURES/ERROR/INFO)"],
                ["Admin & Ops", "POST /api/v1/admin/diagnostics/run", "Live self-test across TensorFlow models & OpenCV"],
                ["Admin & Ops", "POST /api/v1/admin/training/start", "Background mass neural training & hot-reload of .keras models"],
                ["Admin & Ops", "POST /api/v1/admin/datasets/upload", "Upload custom Laravel MySQL CSV dataset & auto-retrain"],
            ],
            [29 * mm, 61 * mm, 84 * mm],
            styles,
        )
    )

    # --- 7. RUNNING & MONITORING ---
    story.append(Spacer(1, 8))
    story.append(Paragraph("7. Running, Monitoring & Mass-Retraining in Production", styles["H1"]))
    story.append(
        Paragraph(
            "<b>1. Start the AI Engine:</b> Run inside <b>e:\\AI-engine-Project\\python-ai-engine</b>:<br/>"
            "<font face='Courier'>.venv\\Scripts\\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000</font>",
            styles["Body"],
        )
    )
    story.append(
        Paragraph(
            "<b>2. Admin Operations Dashboard (http://127.0.0.1:8000/):</b> Monitor real-time <b>Model Accuracy %</b>, "
            "<b>API Success Rate %</b>, <b>AI Failures</b>, <b>Avg/P95 Latency</b>, filterable <b>Failure Logs</b>, "
            "test all <b>17 Automation / Auto-Mail / Enterprise AI agents</b>, chat with the <b>AI Ops Bot</b>, or "
            "upload fresh Laravel CSV exports to run <b>Mass Neural Retraining</b> with zero downtime.",
            styles["Body"],
        )
    )
    story.append(
        Paragraph(
            "<b>3. Enable Live SMTP Emails:</b> Copy <b>.env.example</b> to <b>.env</b> and configure "
            "<b>SMTP_HOST</b>, <b>SMTP_PORT</b>, <b>SMTP_USER</b>, <b>SMTP_PASSWORD</b>, and <b>SMTP_FROM_EMAIL</b>. "
            "Until configured, mail endpoints safely operate in <b>dry_run</b> mode so you can preview every drafted email.",
            styles["Body"],
        )
    )

    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    print(f"PDF generated successfully -> {OUT_PDF} ({OUT_PDF.stat().st_size:,} bytes)")


if __name__ == "__main__":
    generate_pdf()
