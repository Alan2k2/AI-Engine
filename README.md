# Workforce & Project Management AI Engine

![Python](https://img.shields.io/badge/Python-3.10-blue?logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi)
![TensorFlow](https://img.shields.io/badge/TensorFlow-2.18%20%2F%20Keras-FF6F00?logo=tensorflow)
![OpenCV](https://img.shields.io/badge/OpenCV-Vision%20AI-5C3EE8?logo=opencv)
![Redis](https://img.shields.io/badge/Redis-Sessions%20%26%20Cache-DC382D?logo=redis)
![Laravel](https://img.shields.io/badge/Laravel-MySQL%20Integration-FF2D20?logo=laravel)
![AWS](https://img.shields.io/badge/AWS%20EC2-t3.micro%20Ready-232F3E?logo=amazonaws)

An enterprise-grade **AI Microservice** built with **Python, FastAPI, TensorFlow/Keras, NumPy, Pandas, scikit-learn, OpenCV, and Redis** designed to plug directly into an existing **Laravel + MySQL** Project Management & Employee Management System.

Laravel remains your single source of truth — it sends attendance logs, tasks, project metrics, emails, and check-in photos to the AI Engine, which runs **Daily, Weekly, Monthly, and Yearly analytics**, **deep neural predictions**, **autonomous PMS workflows**, and **AI auto-mail**, then returns structured JSON reports and executable actions back to Laravel.

---

## Table of Contents

1. [System Workflow Flowchart](#1-system-workflow-flowchart)
2. [Bidirectional API Sequence Diagram](#2-bidirectional-api-sequence-diagram)
3. [Entity-Relationship (ER) Diagram](#3-entity-relationship-er-diagram)
4. [Core AI Capabilities & Neural Models](#4-core-ai-capabilities--neural-models)
5. [How to Send Data: Laravel to AI Engine APIs](#5-how-to-send-data-laravel-to-ai-engine-apis)
6. [How to Receive & Use AI Answers: AI Engine to Laravel](#6-how-to-receive--use-ai-answers-ai-engine-to-laravel)
7. [Using the AI Chat Bot & Automation APIs](#7-using-the-ai-chat-bot--automation-apis)
8. [Complete API Reference (28+ Endpoints)](#8-complete-api-reference-28-endpoints)
9. [Admin Operations Dashboard, Telemetry & Mass Training](#9-admin-operations-dashboard-telemetry--mass-training)
10. [Local Setup & AWS EC2 Deployment (t3.micro + HTTPS)](#10-local-setup--aws-ec2-deployment-t3micro--https)

---

## 1. System Workflow Flowchart

```mermaid
flowchart TD
    A["Laravel + MySQL PMS (Source of Truth)"] -->|"POST /api/v1/analyze, /automation/*, /mail/*, /vision/*"| B["FastAPI Gateway & Auth (X-API-Key / Redis Bearer)"]
    B --> C["Telemetry Middleware (Latency, Success Rate, Failure Logs)"]
    B --> D["Analytics Engine (NumPy & Pandas)"]
    B --> E["TensorFlow Neural Suite (70,000-Sample Models)"]
    B --> F["OpenCV Vision Module (Face & Quality Check)"]
    B --> G["Autonomous PMS & Auto-Mail Agents"]

    D --> D1["Daily / Weekly / Monthly / Yearly Rollups"]
    E --> E1["BurnoutRiskNet (97.93% Acc)"]
    E --> E2["ProductivityForecastNet (97.83% Acc)"]
    E --> E3["AnomalyAutoencoder (96.02% Acc)"]

    D1 --> H["Unified AI Report & Action Builder"]
    E1 --> H
    E2 --> H
    E3 --> H
    F --> H
    G --> H

    H --> I["Redis Cache (Reports, Sessions, Chat Memory)"]
    H -->|"Synchronous JSON Response"| A
    H -->|"Async HMAC-SHA256 Webhook Callback"| J["Laravel AIWebhookController (/api/webhooks/ai-*)"]
    J --> A
    C --> K["Admin Operations Dashboard (Accuracy, Failures, Logs, Mass Training & Chat Bot)"]
    I --> K
```

---

## 2. Bidirectional API Sequence Diagram

```mermaid
sequenceDiagram
    autonumber
    participant L as Laravel + MySQL PMS
    participant AI as Python FastAPI AI Engine
    participant TF as TensorFlow Neural Models
    participant R as Redis Cache
    participant W as Laravel Webhook Receiver

    L->>AI: POST /api/v1/analyze (X-API-Key + Employee, Attendance, Tasks JSON)
    AI->>AI: Compute Daily, Weekly, Monthly & Yearly KPIs (NumPy/Pandas)
    AI->>TF: Run BurnoutRiskNet, ForecastNet & AnomalyAutoencoder
    TF-->>AI: Burnout %, 4-Horizon Forecasts, Anomaly Score
    AI->>R: Cache Report by report_id & employee_id (24h TTL)
    AI-->>L: HTTP 200 JSON (Full Report + Recommendations)
    opt callback_url provided
        AI->>W: POST callback_url (Header: X-AI-Engine-Signature HMAC-SHA256)
        W->>W: Verify HMAC Signature & Save to MySQL ai_reports
        W-->>AI: HTTP 200 { received: true }
    end
    L->>AI: POST /api/v1/chat (employee_id + question)
    AI->>R: Load Cached Report
    AI-->>L: Structured AI Answer + Intent + Follow-ups
```

---

## 3. Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    EMPLOYEES ||--o{ ATTENDANCE_LOGS : logs
    EMPLOYEES ||--o{ TASKS : assigned_to
    EMPLOYEES ||--o{ AI_REPORTS : analyzed_in
    EMPLOYEES ||--o{ AI_ALERTS : triggers
    PROJECTS ||--o{ TASKS : contains
    AI_REPORTS ||--o{ CHAT_MESSAGES : queried_by
    NEURAL_MODELS ||--o{ AI_REPORTS : predicts_for

    EMPLOYEES {
        string id PK
        string full_name
        string email
        string department
        string role
        float daily_capacity_hours
    }

    PROJECTS {
        string id PK
        string name
        string status
        date deadline
        float total_budget_usd
    }

    ATTENDANCE_LOGS {
        int id PK
        string employee_id FK
        date work_date
        string status
        float worked_hours
        boolean is_late_login
        int late_minutes
        boolean is_early_logout
        int early_logout_minutes
        string leave_type
    }

    TASKS {
        string id PK
        string project_id FK
        string employee_id FK
        string title
        string priority
        string status
        float estimated_hours
        float actual_hours
        float quality_score
        datetime due_date
        datetime completed_at
    }

    AI_REPORTS {
        string report_id PK
        string employee_id FK
        float productivity_score
        float attendance_rate_pct
        float burnout_risk_pct
        float forecast_next_month
        float anomaly_score
        string performance_segment
        json full_report_json
        datetime generated_at
    }

    AI_ALERTS {
        int id PK
        string employee_id FK
        string severity
        string category
        string title
        string action
        datetime created_at
    }

    NEURAL_MODELS {
        string model_name PK
        string keras_file
        int samples_trained
        float val_mae
        float val_mse
        float accuracy_pct
        datetime trained_at
    }

    CHAT_MESSAGES {
        int id PK
        string report_id FK
        string intent
        text user_message
        text ai_reply
        datetime created_at
    }
```

---

## 4. Core AI Capabilities & Neural Models

### Attendance & Productivity Analysis (Daily, Weekly, Monthly, Yearly)
- **Attendance Metrics:** Total working days, Present days, Absent days, Half days, Leave days, Late login count, Early logout count, Total working hours, Average daily working hours, Attendance rate %, Punctuality score (0–100), Overtime hours, and Present streak.
- **Productivity Metrics:** Average daily productivity, Period productivity score, Tasks completed, Pending tasks, Overdue tasks, Task quality %, Time efficiency %, Deadline performance %, Daily improvement/decline trend, Focus index, and Workload capacity %.

### Mass-Trained TensorFlow / Keras Neural Models (`70,000` Samples)
| Model File | Architecture | Samples | Val MAE | Accuracy | Purpose |
|---|---|---|---|---|---|
| `burnout_risk_model.keras` | `8 -> 64 -> BN -> Drop -> 32 -> 16 -> 1` | 50,000 | `0.0207` | **97.93%** | Predicts burnout & attrition risk % |
| `productivity_forecast_model.keras` | `8 -> 64 -> BN -> Drop -> 32 -> 16 -> 5` | 50,000 | `0.0217` | **97.83%** | Forecasts Next Day, Week, Month, Year + Deadline Hit % |
| `anomaly_autoencoder.keras` | `6 -> 16 -> 8 -> 3 -> 8 -> 16 -> 6` | 20,000 | `0.0398` | **96.02%** | Detects behavioral & attendance anomalies via RMSE |

### Additional Built-In AI Modules
- **OpenCV Vision Verification:** Face detection (Haar Cascade), Laplacian blur score, and HSV lighting quality check for Laravel photo check-ins.
- **6 PMS Automations:** Smart Auto-Task Assignment, Sprint Auto-Rebalancer, AI Effort & Deadline Estimator, Project Health & Slip Predictor, Automated Daily Standup Digest, and Autonomous Escalation Rules.
- **5 Auto-Mail & Autonomous Agents:** AI Email Auto-Reply (intent/urgency + SMTP send), Smart Auto-Send Mailer (6 templates), Autonomous Multi-Step Workflow Runner, Meeting Action-Item Extractor, and AI Leave Approval Advisor.
- **6 Enterprise AI Modules:** Performance Appraisal & Increment Advisor, Attrition & Retention Plan, Client SLA & Penalty Guard, Budget & CPI Burn-Rate Forecaster, Skill-Gap & Bus-Factor Analyzer, and Automated Cron Job Schedules.

---

## 5. How to Send Data: Laravel to AI Engine APIs

### Step 1: Copy the Integration Files into Laravel
Copy from `python-ai-engine/laravel-integration/`:
- `AIEngineService.php` → `app/Services/AIEngineService.php`
- `AIWebhookController.php` → `app/Http/Controllers/AIWebhookController.php`
- Add routes from `routes_api_snippet.php` → `routes/api.php`

### Step 2: Configure Laravel `.env`
```env
AI_ENGINE_URL=https://13-210-255-65.sslip.io   # or http://127.0.0.1:8000 locally
AI_ENGINE_API_KEY=laravel_ai_secret_key_change_me
AI_ENGINE_CALLBACK_SECRET=laravel_webhook_hmac_secret_change_me
```

### Step 3: Send Employee Attendance & Tasks from a Laravel Controller
```php
<?php

namespace App\Http\Controllers;

use App\Models\Employee;
use App\Services\AIEngineService;

class EmployeeAIController extends Controller
{
    public function analyze(int $employeeId, AIEngineService $ai)
    {
        $emp = Employee::with(['attendanceLogs', 'tasks'])->findOrFail($employeeId);

        $report = $ai->analyzeEmployee(
            employee: [
                'id'                   => (string) $emp->id,
                'full_name'            => $emp->name,
                'email'                => $emp->email,
                'department'           => $emp->department ?? 'Engineering',
                'role'                 => $emp->role ?? 'employee',
                'daily_capacity_hours' => (float) ($emp->daily_hours ?? 8.0),
            ],
            attendanceLogs: $emp->attendanceLogs->map(fn ($r) => [
                'work_date'            => $r->work_date->format('Y-m-d'),
                'status'               => $r->status, // present|absent|half_day|leave|holiday|weekend
                'worked_hours'         => (float) $r->worked_hours,
                'is_late_login'        => (bool) $r->is_late_login,
                'late_minutes'         => (int) $r->late_minutes,
                'is_early_logout'      => (bool) $r->is_early_logout,
                'early_logout_minutes' => (int) $r->early_logout_minutes,
                'leave_type'           => $r->leave_type,
            ])->values()->all(),
            tasks: $emp->tasks->map(fn ($t) => [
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
            ])->values()->all(),
            periods: ['daily', 'weekly', 'monthly', 'yearly'],
            callbackUrl: url('/api/webhooks/ai-report') // Optional async return webhook
        );

        return response()->json($report);
    }
}
```

### Direct `curl` Example (Testing Any Endpoint)
```bash
curl -X POST http://127.0.0.1:8000/api/v1/analyze \
  -H "X-API-Key: laravel_ai_secret_key_change_me" \
  -H "Content-Type: application/json" \
  -d @python-ai-engine/datasets/laravel_sample_payload.json
```

---

## 6. How to Receive & Use AI Answers: AI Engine to Laravel

### Option A: Immediate Synchronous Response
`$ai->analyzeEmployee(...)` immediately returns the full JSON report:
```json
{
  "report_id": "rep_93ab4d22e4a7492d",
  "overall_attendance": {
    "total_working_days": 42, "present_days": 38, "late_login_count": 6,
    "average_daily_working_hours": 8.53, "attendance_rate_pct": 92.86
  },
  "overall_productivity": {
    "period_productivity_score": 88.41, "total_tasks_completed": 20,
    "pending_tasks": 3, "overdue_tasks": 2, "task_quality": 90.4,
    "time_efficiency": 92.1, "deadline_performance": 90.9, "trend_direction": "improving"
  },
  "daily_reports": [ "..." ],
  "weekly_reports": [ "..." ],
  "monthly_reports": [ "..." ],
  "yearly_reports": [ "..." ],
  "ai_predictions": {
    "engine": "tensorflow-keras-mass-trained",
    "burnout_risk_pct": 23.41,
    "burnout_level": "low",
    "forecast_next_day_score": 85.1,
    "forecast_next_week_score": 84.4,
    "forecast_next_month_score": 83.55,
    "forecast_next_year_score": 82.11,
    "deadline_hit_probability_pct": 89.2,
    "anomaly_score": 3.77,
    "performance_segment": "Star Performer",
    "recommendations": [ "..." ]
  }
}
```

### Option B: Asynchronous HMAC-SHA256 Return Webhook
When `callback_url` is set (or configured in the Admin UI **`Laravel & Secrets`** tab), the AI Engine POSTs the report back to Laravel with header **`X-AI-Engine-Signature`**:

```php
// routes/api.php
Route::prefix('webhooks')->group(function () {
    Route::post('/ai-report',     [AIWebhookController::class, 'receiveReport']);
    Route::post('/ai-automation', [AIWebhookController::class, 'receiveAutomationAction']);
    Route::post('/ai-alert',      [AIWebhookController::class, 'receiveAlert']);
});
```
`AIWebhookController.php` verifies `hash_hmac('sha256', $request->getContent(), env('AI_ENGINE_CALLBACK_SECRET'))` before saving the report or executing automated task reassignments in MySQL.

---

## 7. Using the AI Chat Bot & Automation APIs

```php
// 1. Ask the AI Chat Bot about an employee's report (daily/weekly/monthly/yearly/burnout/coaching)
$answer = $ai->chat(
    employeeId: '101',
    message: 'Show monthly productivity, burnout risk, and coaching advice'
);
// Returns: ['intent' => 'monthly_report', 'reply' => '...', 'suggested_followups' => [...]]

// 2. Auto-Assign a new task to the best employee
$decision = $ai->autoAssignTask($taskArray, $candidateEmployees);
$task->update(['employee_id' => $decision['recommended_employee_id']]);

// 3. AI Email Auto-Reply (classifies intent, drafts reply, optionally sends via SMTP)
$mail = $ai->autoReplyEmail([
    'from_email'  => 'employee@company.com',
    'sender_name' => 'Arjun',
    'subject'     => 'Need 2 days deadline extension',
    'body'        => 'The payment API sandbox is down and I need 2 extra days.',
    'context'     => ['project_name' => 'ERP v3', 'deadline' => '2026-12-31'],
    'auto_send'   => true,
]);

// 4. OpenCV Check-In Photo Verification
$vision = $ai->verifyCheckInPhoto(storage_path('app/checkins/selfie.jpg'));
```

---

## 8. Complete API Reference (28+ Endpoints)

Interactive Swagger docs are live at **`/docs`** (e.g., `http://127.0.0.1:8000/docs`).

| Category | Method & Endpoint | Description |
|---|---|---|
| **Health & Auth** | `GET /api/v1/health` | TensorFlow, OpenCV, Redis & mass-training metrics health |
| | `POST /api/v1/sessions` | Exchange `LARAVEL_API_KEY` for a Redis Bearer session token |
| **Core Analytics** | `POST /api/v1/analyze` | Full Daily / Weekly / Monthly / Yearly + Neural report |
| | `POST /api/v1/analyze/team` | Batch team analysis + org averages |
| | `GET /api/v1/reports/{report_id}` | Fetch cached report from Redis |
| **Vision & Chat** | `POST /api/v1/vision/verify-checkin` | OpenCV face detection, blur & lighting check |
| | `POST /api/v1/chat` | AI Chat Bot for employee reports & AI Ops telemetry |
| **PMS Automations** | `POST /api/v1/automation/assign-task` | Smart Auto-Task Assignment |
| | `POST /api/v1/automation/rebalance-sprint` | Sprint Auto-Rebalancer for overloaded/high-burnout teams |
| | `POST /api/v1/automation/estimate-task` | AI Effort, Buffer & Deadline Estimator |
| | `POST /api/v1/automation/project-health` | Project Health Score (0–100) & Slip Predictor |
| | `POST /api/v1/automation/standup-digest` | Automated Daily Standup Markdown Digest |
| | `POST /api/v1/automation/evaluate-rules` | Escalation & Policy Action Engine |
| **Auto-Mail & Agents** | `POST /api/v1/mail/auto-reply` | Incoming email intent classification + SMTP auto-reply |
| | `POST /api/v1/mail/send-smart` | 6 automated email templates (burnout, overdue, reports, etc.) |
| | `POST /api/v1/agent/run-workflow` | Multi-step autonomous workflow runner |
| | `POST /api/v1/agent/extract-meeting-actions` | Extract tasks, decisions & blockers from transcripts |
| | `POST /api/v1/agent/evaluate-leave` | AI Leave Approval Advisor + drafted response email |
| **Enterprise AI** | `POST /api/v1/enterprise/appraisal` | Performance rating (1–5), tier & increment band |
| | `POST /api/v1/enterprise/retention-plan` | Attrition flight risk % & HR retention actions |
| | `POST /api/v1/enterprise/sla-guard` | Client SLA breach %, penalty exposure & client draft |
| | `POST /api/v1/enterprise/budget-forecast` | Project CPI, projected final cost & margin actions |
| | `POST /api/v1/enterprise/skill-gap` | Missing skills & Bus-Factor-1 risk analyzer |
| | `GET/POST /api/v1/enterprise/schedules` | Manage & trigger recurring cron AI jobs |
| **Admin & Ops** | `GET /api/v1/admin/telemetry` | Model Accuracy %, API Success Rate %, Failures & Latency |
| | `GET/DELETE /api/v1/admin/logs` | Filterable live AI execution & failure logs |
| | `POST /api/v1/admin/diagnostics/run` | Live self-test across TensorFlow models & OpenCV |
| | `POST /api/v1/admin/training/start` | Background mass neural training + live `.keras` hot-reload |
| | `POST /api/v1/admin/datasets/upload` | Upload Laravel MySQL CSV dataset & auto-retrain |
| | `GET/POST /api/v1/admin/integration/config` | Live Laravel URL, API Key, HMAC Secret & SMTP editor |
| | `POST /api/v1/admin/integration/test-callback` | Send signed HMAC ping to test AI → Laravel webhook |

---

## 9. Admin Operations Dashboard, Telemetry & Mass Training

Open **`http://<YOUR-HOST>/`** in your browser to access the 6-tab Admin Console + live Chat Bot sidebar:
1. **`AI Metrics & Logs`** — Overall Model Accuracy %, API Success Rate %, Failures, Avg/P95 Latency, Endpoint Table, Filterable Failure Logs, and **Run AI Self-Diagnostics**.
2. **`AI Automations (6)`** — Live interactive tester for all 6 PMS automation agents.
3. **`Auto-Mail & Agents (5)`** — Live tester for Email Auto-Reply, Smart SMTP Mailer, Meeting Extractor, Leave Advisor, and Autonomous Workflow.
4. **`Enterprise AI (6)`** — Appraisal, Retention, SLA Guard, Budget/CPI, Skill-Gap, and Automated Cron Schedules.
5. **`Laravel & Secrets`** — Configure Laravel Base URL, Return Callback URL, generate/rotate API Key & HMAC Secret, configure SMTP, save directly to `.env`, and click **Test AI → Laravel Return API**.
6. **`Mass Training`** — Retrain all 3 TensorFlow models on up to 500,000 samples or upload custom CSV exports from Laravel MySQL.

---

## 10. Local Setup & AWS EC2 Deployment (`t3.micro` + HTTPS)

### Run Locally (Windows / Linux / macOS)
```bash
cd python-ai-engine
python -m venv .venv
# Windows: .venv\Scripts\activate  |  Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### Deploy on AWS EC2 (`t3.micro` Free Tier — IP-Only, No Domain Needed)
Open Security Group ports **`22`**, **`80`**, and **`443`**, SSH into Ubuntu EC2, and run:
```bash
sudo apt-get update && sudo apt-get install -y git
git clone https://github.com/Alan2k2/AI-Engine.git
cd AI-Engine/python-ai-engine
chmod +x deploy/aws-ec2-setup.sh
./deploy/aws-ec2-setup.sh
```
The script automatically adds a **4 GB swap file** (for `t3.micro` stability), builds Docker + Redis (64 MB cap), and configures Nginx on Port 80.

### Enable Free Trusted HTTPS Without Buying a Domain (`sslip.io` + Let's Encrypt)
Replace `<EC2-IP-DASHED>` (e.g. `13-210-255-65` for IP `13.210.255.65`):
```bash
sudo apt-get install -y certbot python3-certbot-nginx
sudo sed -i 's/server_name _;/server_name <EC2-IP-DASHED>.sslip.io;/' /etc/nginx/sites-available/ai-engine
sudo nginx -t && sudo systemctl reload nginx
sudo certbot --nginx -d <EC2-IP-DASHED>.sslip.io
```

### Complete Printable PDF Guide
See [Laravel_AI_Engine_Complete_Guide.pdf](Laravel_AI_Engine_Complete_Guide.pdf) included in the repository root.
