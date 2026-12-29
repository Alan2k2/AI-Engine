import hashlib
import hmac
import json
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal, Optional

import httpx
from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.analytics.attendance import analyze_attendance
from app.analytics.period_engine import build_period_reports
from app.analytics.productivity import analyze_productivity
from app.automation.enterprise_agent import (
    AppraisalRequest,
    BudgetForecastRequest,
    RetentionRequest,
    ScheduleCreateRequest,
    SkillGapRequest,
    SlaGuardRequest,
    add_schedule,
    analyze_skill_gaps,
    evaluate_retention_risk,
    evaluate_sla_guard,
    forecast_project_budget,
    generate_appraisal,
    list_schedules,
    trigger_schedule_now,
)
from app.automation.mail_agent import (
    AutoReplyMailRequest,
    AutonomousWorkflowRequest,
    LeaveEvaluationRequest,
    MeetingNotesRequest,
    SmartSendMailRequest,
    build_and_send_smart_email,
    evaluate_leave_request,
    extract_meeting_actions,
    process_auto_reply,
    run_autonomous_workflow,
)
from app.automation.pms_agent import (
    AutoAssignRequest,
    ProjectHealthRequest,
    RuleEvalRequest,
    SprintRebalanceRequest,
    StandupDigestRequest,
    TaskEstimateRequest,
    auto_assign_task,
    estimate_task_effort,
    evaluate_automation_rules,
    evaluate_project_health,
    generate_standup_digest,
    rebalance_sprint,
)
from app.chat.assistant import answer_from_report
from app.config import settings
from app.ml.sklearn_insights import assemble_neural_predictions
from app.ml.tf_models import TF_AVAILABLE, neural_suite
from app.ml.vision_opencv import CV2_AVAILABLE, verify_checkin_image
from app.redis_store import redis_store
from app.schemas import (
    AnalyzeRequest,
    AttendanceReport,
    ChatRequest,
    CreateSessionRequest,
    FullAnalysisReport,
    ProductivityReport,
    TeamAnalyzeRequest,
    VisionCheckInResponse,
)
from app.telemetry import telemetry

ROOT_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = Path(__file__).resolve().parent / "static"
DATA_DIR = ROOT_DIR / "datasets"
DATA_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(
    title="Laravel Workforce AI Engine (Python + TensorFlow + OpenCV + NumPy)",
    version="1.2.0",
    description="AI Engine with Observability, Accuracy/Failure Telemetry, Live Logs, Admin Mass Training, Chat Bot, and Laravel Integration.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def telemetry_middleware(request: Request, call_next):
    path = request.url.path
    # Skip high-frequency polling endpoints from inflating request counters
    skip_metrics = path in ("/", "/api/v1/admin/telemetry", "/api/v1/admin/logs", "/api/v1/admin/training/status")
    t0 = time.perf_counter()
    try:
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        if path.startswith("/api/v1/") and not skip_metrics:
            err_detail = f"HTTP {response.status_code} on {request.method} {path}" if response.status_code >= 400 else None
            telemetry.record_http_call(path, response.status_code, elapsed_ms, err_detail)
        return response
    except Exception as exc:
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        telemetry.record_http_call(path, 500, elapsed_ms, str(exc))
        raise


telemetry.log_event(
    level="INFO",
    category="system",
    endpoint="startup",
    status_code=200,
    latency_ms=0.0,
    message=f"AI Engine booted | engine={neural_suite.engine_name} | TF={TF_AVAILABLE} | OpenCV={CV2_AVAILABLE} | Redis={redis_store.connected}",
)

# Live state for background Admin Mass Training & recent reports index
_training_lock = threading.Lock()
_training_state: dict = {
    "status": "idle",
    "stage": "Ready for mass training or retraining.",
    "progress_pct": 0,
    "started_at": None,
    "finished_at": None,
    "error": None,
}
_recent_reports_index: list[dict] = []


class MassTrainRequest(BaseModel):
    workforce_samples: int = Field(default=50_000, ge=1_000, le=500_000)
    anomaly_samples: int = Field(default=20_000, ge=1_000, le=200_000)
    epochs: int = Field(default=20, ge=3, le=100)
    batch_size: int = Field(default=256, ge=32, le=2048)
    regenerate_datasets: bool = True


def verify_auth(
    authorization: Optional[str] = Header(default=None),
    x_api_key: Optional[str] = Header(default=None),
) -> dict:
    if x_api_key and x_api_key == settings.LARAVEL_API_KEY:
        return {"auth_type": "api_key", "client": "Laravel-PMS"}

    if authorization and authorization.startswith("Bearer "):
        token = authorization.removeprefix("Bearer ").strip()
        session = redis_store.get_json(f"ai_py:session:{token}")
        if session:
            return session

    raise HTTPException(
        status_code=401,
        detail="Unauthorized. Provide X-API-Key or Authorization: Bearer <session_token>.",
    )


async def _dispatch_callback(callback_url: str, report_dict: dict) -> bool:
    body = json.dumps(report_dict, default=str).encode("utf-8")
    signature = hmac.new(
        settings.LARAVEL_CALLBACK_SECRET.encode("utf-8"), body, hashlib.sha256
    ).hexdigest()
    t0 = time.perf_counter()
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                callback_url,
                content=body,
                headers={
                    "Content-Type": "application/json",
                    "X-AI-Engine-Signature": signature,
                },
            )
            ms = (time.perf_counter() - t0) * 1000.0
            if not resp.is_success:
                telemetry.log_event(
                    level="ERROR",
                    category="inference",
                    endpoint=callback_url,
                    status_code=resp.status_code,
                    latency_ms=ms,
                    message=f"Laravel webhook callback failed ({resp.status_code})",
                    error_detail=resp.text[:300],
                )
            return resp.is_success
    except Exception as exc:
        ms = (time.perf_counter() - t0) * 1000.0
        telemetry.log_event(
            level="ERROR",
            category="inference",
            endpoint=callback_url,
            status_code=502,
            latency_ms=ms,
            message="Laravel webhook callback unreachable",
            error_detail=str(exc),
        )
        return False


def _run_full_analysis(req: AnalyzeRequest) -> FullAnalysisReport:
    cap = req.employee.daily_capacity_hours or settings.STANDARD_DAILY_HOURS

    overall_att = analyze_attendance(req.attendance_logs, standard_daily_hours=cap)
    overall_prod, daily_scores = analyze_productivity(
        req.attendance_logs, req.tasks, daily_capacity_hours=cap
    )

    daily = build_period_reports(req.attendance_logs, req.tasks, "daily", cap) if "daily" in req.periods else []
    weekly = build_period_reports(req.attendance_logs, req.tasks, "weekly", cap) if "weekly" in req.periods else []
    monthly = build_period_reports(req.attendance_logs, req.tasks, "monthly", cap) if "monthly" in req.periods else []
    yearly = build_period_reports(req.attendance_logs, req.tasks, "yearly", cap) if "yearly" in req.periods else []

    raw_nn = neural_suite.predict(overall_att, overall_prod)
    ai_predictions = assemble_neural_predictions(
        raw_nn, overall_att, overall_prod, req.attendance_logs, daily_scores
    )

    return FullAnalysisReport(
        report_id=f"rep_{uuid.uuid4().hex[:16]}",
        generated_at=datetime.now(timezone.utc).isoformat(),
        employee=req.employee,
        overall_attendance=overall_att,
        overall_productivity=overall_prod,
        daily_reports=daily,
        weekly_reports=weekly,
        monthly_reports=monthly,
        yearly_reports=yearly,
        ai_predictions=ai_predictions,
        callback_dispatched=False,
    )


def _store_report(report: FullAnalysisReport, report_dict: dict) -> None:
    redis_store.set_json(f"ai_py:report:{report.report_id}", report_dict, ttl=86400)
    redis_store.set_json(f"ai_py:latest_emp:{report.employee.id}", report_dict, ttl=86400)
    summary = {
        "report_id": report.report_id,
        "employee_id": report.employee.id,
        "full_name": report.employee.full_name,
        "department": report.employee.department,
        "productivity_score": report.overall_productivity.period_productivity_score,
        "burnout_risk_pct": report.ai_predictions.burnout_risk_pct,
        "generated_at": report.generated_at,
    }
    _recent_reports_index[:] = [r for r in _recent_reports_index if r["employee_id"] != report.employee.id]
    _recent_reports_index.insert(0, summary)
    del _recent_reports_index[25:]


def _execute_mass_training_bg(
    workforce_samples: int,
    anomaly_samples: int,
    epochs: int,
    batch_size: int,
    regenerate_datasets: bool,
) -> None:
    from training.train_mass_models import run_mass_training

    t0 = time.perf_counter()

    def on_progress(stage: str, pct: int) -> None:
        _training_state["stage"] = stage
        _training_state["progress_pct"] = pct

    try:
        telemetry.log_event(
            level="INFO",
            category="training",
            endpoint="/api/v1/admin/training/start",
            status_code=200,
            latency_ms=0.0,
            message=f"Mass training started: wf={workforce_samples}, anom={anomaly_samples}, epochs={epochs}",
        )
        metrics = run_mass_training(
            workforce_samples=workforce_samples,
            anomaly_samples=anomaly_samples,
            epochs=epochs,
            batch_size=batch_size,
            regenerate_datasets=regenerate_datasets,
            progress_cb=on_progress,
        )
        neural_suite._load_saved_models()
        neural_suite.training_metrics = metrics
        _training_state["status"] = "completed"
        _training_state["progress_pct"] = 100
        _training_state["finished_at"] = datetime.now(timezone.utc).isoformat()
        _training_state["error"] = None
        telemetry.log_event(
            level="INFO",
            category="training",
            endpoint="/api/v1/admin/training/start",
            status_code=200,
            latency_ms=(time.perf_counter() - t0) * 1000.0,
            message=f"Mass training completed ({metrics['datasets']['total_samples']:,} samples) in {metrics['elapsed_seconds']}s — models hot-reloaded.",
        )
    except Exception as exc:
        _training_state["status"] = "failed"
        _training_state["stage"] = f"Training failed: {exc}"
        _training_state["error"] = str(exc)
        _training_state["finished_at"] = datetime.now(timezone.utc).isoformat()
        telemetry.log_event(
            level="ERROR",
            category="training",
            endpoint="/api/v1/admin/training/start",
            status_code=500,
            latency_ms=(time.perf_counter() - t0) * 1000.0,
            message="Mass neural training FAILED",
            error_detail=str(exc),
        )
    finally:
        _training_lock.release()


@app.get("/", include_in_schema=False)
def ui_home():
    index_path = STATIC_DIR / "index.html"
    if not index_path.exists():
        raise HTTPException(status_code=404, detail="UI index.html not found")
    return FileResponse(index_path)


@app.get("/api/v1/health")
def health():
    return {
        "status": "ok",
        "service": "Python Workforce AI Engine",
        "tensorflow_available": TF_AVAILABLE,
        "neural_engine": neural_suite.engine_name,
        "opencv_available": CV2_AVAILABLE,
        "redis_connected": redis_store.connected,
        "mass_training_metrics": neural_suite.training_metrics,
    }


@app.post("/api/v1/sessions")
def create_session(req: CreateSessionRequest):
    if req.api_key != settings.LARAVEL_API_KEY:
        raise HTTPException(status_code=401, detail="Invalid Laravel API key")

    token = f"sess_{uuid.uuid4().hex}"
    session_data = {
        "session_token": token,
        "client_name": req.client_name,
        "employee_id": req.employee_id,
        "scope": req.scope,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    redis_store.set_json(f"ai_py:session:{token}", session_data, ttl=settings.SESSION_TTL_SECONDS)
    return {"session_token": token, "ttl_seconds": settings.SESSION_TTL_SECONDS, "session": session_data}


@app.post("/api/v1/analyze", response_model=FullAnalysisReport)
async def analyze_employee(req: AnalyzeRequest, _auth: dict = Depends(verify_auth)):
    report = _run_full_analysis(req)
    report_dict = report.model_dump()
    if req.callback_url:
        report.callback_dispatched = await _dispatch_callback(req.callback_url, report_dict)
        report_dict["callback_dispatched"] = report.callback_dispatched
    _store_report(report, report_dict)
    return report


@app.post("/api/v1/analyze/team")
async def analyze_team(req: TeamAnalyzeRequest, _auth: dict = Depends(verify_auth)):
    reports = [_run_full_analysis(item) for item in req.employees_data]
    if not reports:
        return {"team_size": 0, "reports": []}
    for r in reports:
        _store_report(r, r.model_dump())

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "team_size": len(reports),
        "summary": {
            "avg_productivity_score": round(sum(r.overall_productivity.period_productivity_score for r in reports) / len(reports), 2),
            "avg_attendance_rate_pct": round(sum(r.overall_attendance.attendance_rate_pct for r in reports) / len(reports), 2),
            "avg_burnout_risk_pct": round(sum(r.ai_predictions.burnout_risk_pct for r in reports) / len(reports), 2),
            "total_overdue_tasks": sum(r.overall_productivity.overdue_tasks for r in reports),
        },
        "reports": [r.model_dump() for r in reports],
    }
    if req.callback_url:
        payload["callback_dispatched"] = await _dispatch_callback(req.callback_url, payload)
    return payload


@app.get("/api/v1/reports/{report_id}")
def get_cached_report(report_id: str, _auth: dict = Depends(verify_auth)):
    data = redis_store.get_json(f"ai_py:report:{report_id}")
    if not data:
        raise HTTPException(status_code=404, detail="Report not found or expired")
    return data


@app.post("/api/v1/vision/verify-checkin", response_model=VisionCheckInResponse)
async def verify_checkin_photo(photo: UploadFile = File(...), _auth: dict = Depends(verify_auth)):
    content = await photo.read()
    return verify_checkin_image(content)


@app.post("/api/v1/chat")
def chat_with_ai(req: ChatRequest, _auth: dict = Depends(verify_auth)):
    msg_lower = req.message.lower()
    # Allow AI Ops / Telemetry questions directly in the Chat Bot!
    if any(k in msg_lower for k in ("failure", "error", "accuracy", "success rate", "latency", "health", "log", "model")):
        snap = telemetry.snapshot(neural_suite.training_metrics)
        recent_errs = telemetry.get_logs(level="FAILURES", limit=3)
        err_lines = "\n".join([f"• [{e['level']}] {e['endpoint']} ({e['status_code']}): {e['error_detail'] or e['message']}" for e in recent_errs]) or "• Zero failures recorded."
        model_lines = "\n".join([f"• {k}: {v['accuracy_pct']}% accuracy (MAE {v['val_mae']}, {v['epochs_run']} epochs)" for k, v in snap["models"].items()])
        return {
            "intent": "ai_ops_telemetry",
            "reply": (
                f"AI Engine Telemetry & Health:\n"
                f"• Overall Model Accuracy: {snap['overall_model_accuracy_pct']}%\n"
                f"• API Success Rate: {snap['success_rate_pct']}% ({snap['success_count']}/{snap['total_requests']} calls, {snap['failure_count']} failures)\n"
                f"• Latency: Avg {snap['avg_latency_ms']} ms | P95 {snap['p95_latency_ms']} ms\n\n"
                f"Neural Models:\n{model_lines}\n\n"
                f"Recent Failures:\n{err_lines}"
            ),
        }

    report = None
    if req.report_id:
        report = redis_store.get_json(f"ai_py:report:{req.report_id}")
    if report is None and req.employee_id:
        report = redis_store.get_json(f"ai_py:latest_emp:{req.employee_id}")
    if report is None and _recent_reports_index:
        report = redis_store.get_json(f"ai_py:report:{_recent_reports_index[0]['report_id']}")

    if report is None:
        return {
            "intent": "ai_ops_help",
            "reply": "No Laravel employee report has been sent yet. Ask me about 'AI accuracy', 'failures', 'success rate', or 'model health' — or send a Laravel payload to /api/v1/analyze.",
        }

    return answer_from_report(report, req.message)


# --- Admin Observability, Telemetry, Diagnostics & Mass Training Endpoints ---

@app.get("/api/v1/admin/telemetry")
def admin_telemetry(_auth: dict = Depends(verify_auth)):
    snap = telemetry.snapshot(neural_suite.training_metrics)
    snap["engine"] = neural_suite.engine_name
    snap["tensorflow_available"] = TF_AVAILABLE
    snap["opencv_available"] = CV2_AVAILABLE
    snap["redis_connected"] = redis_store.connected
    snap["datasets"] = neural_suite.training_metrics.get("datasets") if neural_suite.training_metrics else None
    return snap


@app.get("/api/v1/admin/logs")
def admin_logs(
    level: str = Query(default="ALL"),
    category: str = Query(default="ALL"),
    limit: int = Query(default=100, ge=1, le=250),
    _auth: dict = Depends(verify_auth),
):
    return {"logs": telemetry.get_logs(level=level, category=category, limit=limit)}


@app.delete("/api/v1/admin/logs")
def admin_clear_logs(_auth: dict = Depends(verify_auth)):
    telemetry.clear_logs()
    telemetry.log_event(
        level="INFO",
        category="system",
        endpoint="/api/v1/admin/logs",
        status_code=200,
        latency_ms=0.0,
        message="Admin cleared AI logs.",
    )
    return {"cleared": True}


@app.post("/api/v1/admin/diagnostics/run")
def admin_run_diagnostics(_auth: dict = Depends(verify_auth)):
    """Runs live sanity & accuracy checks on BurnoutNet, ForecastNet, AnomalyAutoencoder, and OpenCV."""
    t0 = time.perf_counter()
    checks = []

    # Case 1: Healthy high performer -> expects low burnout (<40%) and high forecast (>75)
    healthy_att = AttendanceReport(
        total_working_days=20, present_days=20, absent_days=0, half_days=0, leave_days=0,
        late_login_count=0, early_logout_count=0, total_working_hours=162.0,
        average_daily_working_hours=8.1, attendance_rate_pct=100.0, punctuality_score=100.0,
        overtime_hours=2.0, current_present_streak=20,
    )
    healthy_prod = ProductivityReport(
        average_daily_productivity=91.0, period_productivity_score=92.0, total_tasks_completed=14,
        pending_tasks=1, overdue_tasks=0, task_quality=94.0, time_efficiency=95.0,
        deadline_performance=100.0, daily_productivity_change=4.5, trend_direction="improving",
        focus_index=98.0, workload_capacity_pct=40.0,
    )
    res_healthy = neural_suite.predict(healthy_att, healthy_prod)
    c1_pass = res_healthy["burnout_risk_pct"] < 40.0 and res_healthy["forecast_next_month_score"] > 75.0
    checks.append({"check": "Star Performer Inference", "passed": c1_pass, "burnout_pct": res_healthy["burnout_risk_pct"], "forecast_month": res_healthy["forecast_next_month_score"]})

    # Case 2: Overworked / at-risk employee -> expects high burnout (>55%)
    risk_att = AttendanceReport(
        total_working_days=20, present_days=14, absent_days=4, half_days=2, leave_days=0,
        late_login_count=9, early_logout_count=5, total_working_hours=195.0,
        average_daily_working_hours=11.0, attendance_rate_pct=75.0, punctuality_score=45.0,
        overtime_hours=48.0, current_present_streak=0,
    )
    risk_prod = ProductivityReport(
        average_daily_productivity=48.0, period_productivity_score=50.0, total_tasks_completed=3,
        pending_tasks=6, overdue_tasks=5, task_quality=60.0, time_efficiency=52.0,
        deadline_performance=37.5, daily_productivity_change=-14.0, trend_direction="declining",
        focus_index=40.0, workload_capacity_pct=160.0,
    )
    res_risk = neural_suite.predict(risk_att, risk_prod)
    c2_pass = res_risk["burnout_risk_pct"] > 55.0
    checks.append({"check": "High Burnout Detection", "passed": c2_pass, "burnout_pct": res_risk["burnout_risk_pct"], "anomaly_score": res_risk["anomaly_score"]})

    # Case 3: OpenCV availability
    checks.append({"check": "OpenCV Vision Module", "passed": CV2_AVAILABLE})

    passed_count = sum(1 for c in checks if c["passed"])
    all_passed = passed_count == len(checks)
    ms = round((time.perf_counter() - t0) * 1000.0, 2)
    diag = {
        "ran_at": datetime.now(timezone.utc).isoformat(),
        "passed": passed_count,
        "total": len(checks),
        "all_passed": all_passed,
        "latency_ms": ms,
        "checks": checks,
    }
    telemetry.last_diagnostics = diag
    telemetry.log_event(
        level="INFO" if all_passed else "ERROR",
        category="system",
        endpoint="/api/v1/admin/diagnostics/run",
        status_code=200 if all_passed else 500,
        latency_ms=ms,
        message=f"AI Self-Diagnostics: {passed_count}/{len(checks)} checks passed in {ms} ms",
        error_detail=None if all_passed else json.dumps(checks),
    )
    return diag


@app.get("/api/v1/admin/training/status")
def admin_training_status(_auth: dict = Depends(verify_auth)):
    datasets = [{"name": p.name, "size_kb": round(p.stat().st_size / 1024, 1)} for p in sorted(DATA_DIR.glob("*.csv"))]
    return {
        "job": _training_state,
        "neural_engine": neural_suite.engine_name,
        "metrics": neural_suite.training_metrics,
        "datasets": datasets,
    }


@app.post("/api/v1/admin/training/start")
def admin_start_mass_training(req: MassTrainRequest, _auth: dict = Depends(verify_auth)):
    if not _training_lock.acquire(blocking=False):
        raise HTTPException(status_code=409, detail="A mass training job is already running.")

    _training_state.update(
        {
            "status": "running",
            "stage": "Starting TensorFlow mass neural training...",
            "progress_pct": 2,
            "started_at": datetime.now(timezone.utc).isoformat(),
            "finished_at": None,
            "error": None,
        }
    )
    thread = threading.Thread(
        target=_execute_mass_training_bg,
        args=(req.workforce_samples, req.anomaly_samples, req.epochs, req.batch_size, req.regenerate_datasets),
        daemon=True,
    )
    thread.start()
    return {"started": True, "job": _training_state}


@app.post("/api/v1/admin/datasets/upload")
async def admin_upload_dataset(
    dataset_type: Literal["workforce", "anomaly"] = Form(...),
    file: UploadFile = File(...),
    auto_train: bool = Form(default=True),
    epochs: int = Form(default=15),
    _auth: dict = Depends(verify_auth),
):
    if not file.filename or not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv dataset files are supported.")

    content = await file.read()
    target_name = "workforce_training_50000.csv" if dataset_type == "workforce" else "anomaly_baseline_20000.csv"
    (DATA_DIR / target_name).write_bytes(content)

    started = False
    if auto_train and _training_lock.acquire(blocking=False):
        _training_state.update(
            {
                "status": "running",
                "stage": f"Uploaded {file.filename}; starting TensorFlow training...",
                "progress_pct": 5,
                "started_at": datetime.now(timezone.utc).isoformat(),
                "finished_at": None,
                "error": None,
            }
        )
        thread = threading.Thread(
            target=_execute_mass_training_bg,
            args=(50_000, 20_000, epochs, 256, False),
            daemon=True,
        )
        thread.start()
        started = True

    return {"uploaded": True, "saved_as": target_name, "size_kb": round(len(content) / 1024, 1), "training_started": started}


@app.post("/api/v1/admin/sample-analyze", response_model=FullAnalysisReport)
async def admin_run_sample_laravel_report(_auth: dict = Depends(verify_auth)):
    sample_path = DATA_DIR / "laravel_sample_payload.json"
    if not sample_path.exists():
        from training.generate_datasets import generate_laravel_sample_payload

        generate_laravel_sample_payload()
    payload = json.loads(sample_path.read_text(encoding="utf-8"))
    report = _run_full_analysis(AnalyzeRequest(**payload))
    _store_report(report, report.model_dump())
    return report


# --- Autonomous PMS Automation Agent Endpoints ---

@app.post("/api/v1/automation/assign-task")
def automation_assign_task(req: AutoAssignRequest, _auth: dict = Depends(verify_auth)):
    return auto_assign_task(req)


@app.post("/api/v1/automation/rebalance-sprint")
def automation_rebalance_sprint(req: SprintRebalanceRequest, _auth: dict = Depends(verify_auth)):
    return rebalance_sprint(req)


@app.post("/api/v1/automation/estimate-task")
def automation_estimate_task(req: TaskEstimateRequest, _auth: dict = Depends(verify_auth)):
    return estimate_task_effort(req)


@app.post("/api/v1/automation/project-health")
def automation_project_health(req: ProjectHealthRequest, _auth: dict = Depends(verify_auth)):
    return evaluate_project_health(req)


@app.post("/api/v1/automation/standup-digest")
def automation_standup_digest(req: StandupDigestRequest, _auth: dict = Depends(verify_auth)):
    return generate_standup_digest(req)


@app.post("/api/v1/automation/evaluate-rules")
def automation_evaluate_rules(req: RuleEvalRequest, _auth: dict = Depends(verify_auth)):
    return evaluate_automation_rules(req)


# --- AI Auto-Mail (Auto-Reply & Smart Send) + Autonomous Agent Endpoints ---

@app.post("/api/v1/mail/auto-reply")
def mail_auto_reply(req: AutoReplyMailRequest, _auth: dict = Depends(verify_auth)):
    return process_auto_reply(req)


@app.post("/api/v1/mail/send-smart")
def mail_send_smart(req: SmartSendMailRequest, _auth: dict = Depends(verify_auth)):
    return build_and_send_smart_email(req)


@app.post("/api/v1/agent/run-workflow")
def agent_run_workflow(req: AutonomousWorkflowRequest, _auth: dict = Depends(verify_auth)):
    return run_autonomous_workflow(req)


@app.post("/api/v1/agent/extract-meeting-actions")
def agent_extract_meeting_actions(req: MeetingNotesRequest, _auth: dict = Depends(verify_auth)):
    return extract_meeting_actions(req)


@app.post("/api/v1/agent/evaluate-leave")
def agent_evaluate_leave(req: LeaveEvaluationRequest, _auth: dict = Depends(verify_auth)):
    return evaluate_leave_request(req)


# --- Enterprise Operations AI Suite Endpoints ---

@app.post("/api/v1/enterprise/appraisal")
def enterprise_appraisal(req: AppraisalRequest, _auth: dict = Depends(verify_auth)):
    return generate_appraisal(req)


@app.post("/api/v1/enterprise/retention-plan")
def enterprise_retention(req: RetentionRequest, _auth: dict = Depends(verify_auth)):
    return evaluate_retention_risk(req)


@app.post("/api/v1/enterprise/sla-guard")
def enterprise_sla_guard(req: SlaGuardRequest, _auth: dict = Depends(verify_auth)):
    return evaluate_sla_guard(req)


@app.post("/api/v1/enterprise/budget-forecast")
def enterprise_budget_forecast(req: BudgetForecastRequest, _auth: dict = Depends(verify_auth)):
    return forecast_project_budget(req)


@app.post("/api/v1/enterprise/skill-gap")
def enterprise_skill_gap(req: SkillGapRequest, _auth: dict = Depends(verify_auth)):
    return analyze_skill_gaps(req)


@app.get("/api/v1/enterprise/schedules")
def enterprise_list_schedules(_auth: dict = Depends(verify_auth)):
    return {"schedules": list_schedules()}


@app.post("/api/v1/enterprise/schedules")
def enterprise_add_schedule(req: ScheduleCreateRequest, _auth: dict = Depends(verify_auth)):
    return add_schedule(req)


@app.post("/api/v1/enterprise/schedules/{schedule_id}/run")
def enterprise_trigger_schedule(schedule_id: str, _auth: dict = Depends(verify_auth)):
    res = trigger_schedule_now(schedule_id)
    if not res:
        raise HTTPException(status_code=404, detail="Schedule not found")
    return res


# --- Admin Laravel Integration, Return Callback & Secrets Configuration ---

class IntegrationConfigUpdate(BaseModel):
    laravel_base_url: str
    laravel_callback_url: str
    laravel_api_key: str = Field(min_length=8)
    laravel_callback_secret: str = Field(min_length=8)
    cors_origins: str = ""
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from_email: str = "ai-agent@company.com"


class TestCallbackRequest(BaseModel):
    callback_url: Optional[str] = None


@app.get("/api/v1/admin/integration/config")
def admin_get_integration_config(_auth: dict = Depends(verify_auth)):
    return {
        "laravel_base_url": settings.LARAVEL_BASE_URL,
        "laravel_callback_url": settings.LARAVEL_CALLBACK_URL,
        "laravel_api_key": settings.LARAVEL_API_KEY,
        "laravel_callback_secret": settings.LARAVEL_CALLBACK_SECRET,
        "cors_origins": ",".join(settings.CORS_ORIGINS),
        "smtp_host": settings.SMTP_HOST,
        "smtp_port": settings.SMTP_PORT,
        "smtp_user": settings.SMTP_USER,
        "smtp_password_set": bool(settings.SMTP_PASSWORD),
        "smtp_from_email": settings.SMTP_FROM_EMAIL,
    }


@app.post("/api/v1/admin/integration/config")
def admin_save_integration_config(req: IntegrationConfigUpdate, _auth: dict = Depends(verify_auth)):
    settings.LARAVEL_BASE_URL = req.laravel_base_url.strip().rstrip("/")
    settings.LARAVEL_CALLBACK_URL = req.laravel_callback_url.strip()
    settings.LARAVEL_API_KEY = req.laravel_api_key.strip()
    settings.LARAVEL_CALLBACK_SECRET = req.laravel_callback_secret.strip()
    if req.cors_origins.strip():
        settings.CORS_ORIGINS = [o.strip() for o in req.cors_origins.split(",") if o.strip()]
    settings.SMTP_HOST = req.smtp_host.strip()
    settings.SMTP_PORT = req.smtp_port
    settings.SMTP_USER = req.smtp_user.strip()
    if req.smtp_password:
        settings.SMTP_PASSWORD = req.smtp_password
    settings.SMTP_FROM_EMAIL = req.smtp_from_email.strip()

    settings.save_to_env()
    telemetry.log_event(
        level="INFO",
        category="system",
        endpoint="/api/v1/admin/integration/config",
        status_code=200,
        latency_ms=0.0,
        message=f"Admin updated Laravel API URL ({settings.LARAVEL_CALLBACK_URL}), secrets & SMTP config and saved to .env",
    )
    return {
        "saved": True,
        "env_file": ".env",
        "laravel_base_url": settings.LARAVEL_BASE_URL,
        "laravel_callback_url": settings.LARAVEL_CALLBACK_URL,
        "laravel_api_key": settings.LARAVEL_API_KEY,
        "laravel_callback_secret": settings.LARAVEL_CALLBACK_SECRET,
    }


@app.post("/api/v1/admin/integration/test-callback")
async def admin_test_laravel_callback(req: TestCallbackRequest, _auth: dict = Depends(verify_auth)):
    target = (req.callback_url or settings.LARAVEL_CALLBACK_URL).strip()
    if not target:
        raise HTTPException(status_code=400, detail="No Laravel callback URL configured.")

    test_payload = {
        "event": "ai_callback_test",
        "engine": neural_suite.engine_name,
        "sent_at": datetime.now(timezone.utc).isoformat(),
        "message": "Signed HMAC-SHA256 connectivity test from Python AI Engine to Laravel.",
    }
    body = json.dumps(test_payload).encode("utf-8")
    signature = hmac.new(
        settings.LARAVEL_CALLBACK_SECRET.encode("utf-8"), body, hashlib.sha256
    ).hexdigest()

    t0 = time.perf_counter()
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                target,
                content=body,
                headers={"Content-Type": "application/json", "X-AI-Engine-Signature": signature},
            )
            ms = round((time.perf_counter() - t0) * 1000.0, 2)
            ok = resp.is_success
            telemetry.log_event(
                level="INFO" if ok else "ERROR",
                category="system",
                endpoint=target,
                status_code=resp.status_code,
                latency_ms=ms,
                message=f"Return AI -> Laravel callback test ({resp.status_code}) in {ms} ms",
                error_detail=None if ok else resp.text[:300],
            )
            return {
                "success": ok,
                "target_url": target,
                "http_status": resp.status_code,
                "latency_ms": ms,
                "hmac_signature_sent": signature,
                "laravel_response": resp.text[:500],
            }
    except Exception as exc:
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        telemetry.log_event(
            level="ERROR",
            category="system",
            endpoint=target,
            status_code=502,
            latency_ms=ms,
            message="Return AI -> Laravel callback test FAILED (unreachable)",
            error_detail=str(exc),
        )
        return {
            "success": False,
            "target_url": target,
            "http_status": 502,
            "latency_ms": ms,
            "hmac_signature_sent": signature,
            "error": str(exc),
        }
