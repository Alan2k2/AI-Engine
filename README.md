# Python TensorFlow Attendance & Productivity AI Engine

A 100% offline, pure-Rust AI Engine powered by **Axum**, **MySQL**, **Redis**, and **4 custom Rust Neural Networks**, complete with a **React + Vite + TypeScript** dashboard, an always-on **Chat-Side UI**, and a **Redis-backed API Session & Webhook layer** for Project Management System (PMS) integration.

---

## Core & Must-Add Features

### 1. Attendance Analysis
- Total working days, Present days, Absent days, Half days, Leave days
- Late login count & Early logout count
- Total working hours & Average daily working hours
- **Added:** Attendance rate %, Punctuality score (0–100), Overtime hours, Current present streak

### 2. Productivity Analysis
- Average daily productivity & Monthly productivity score
- Total tasks completed, Pending tasks, Overdue tasks
- Task quality, Time efficiency, Deadline performance
- Daily productivity improvement / decline trend + 14-day visual trend series
- **Added:** Focus & context-switching index, Sprint workload capacity %

### 3. Pure-Rust Neural Engine (`backend/src/neural/`)
Zero external LLM or Python dependencies — built from scratch in Rust with dense layers, ReLU/Sigmoid/Tanh/Linear activations, backpropagation, Adam optimizer, and MySQL weight persistence:
1. **`BurnoutRiskNet`** (`8 -> 16 -> 8 -> 1`): Predicts burnout & attrition risk (0–100%).
2. **`ProductivityForecastNet`** (`8 -> 16 -> 12 -> 3`): Predicts 7-day productivity, 30-day productivity, and deadline hit probability.
3. **`AnomalyAutoencoder`** (`6 -> 4 -> 2 -> 4 -> 6`): Detects abnormal attendance/workforce patterns via reconstruction error.
4. **`IntentClassifierNet`** (`48 -> 24 -> 16 -> 8` + Softmax): Classifies natural-language chat queries into `attendance`, `productivity`, `tasks`, `burnout`, `forecast`, `team`, `coaching`, or `overview`.

### 4. PMS Integration & Redis API Sessions
- `POST /api/sessions` — Exchange `PMS_API_KEY` for a Redis-backed `Bearer` session token (with TTL & RBAC scope)
- `GET /api/sessions/me` & `DELETE /api/sessions/me` — Validate or revoke active sessions
- `POST /api/pms/attendance/sync` — Batch upsert attendance logs from your PMS
- `POST /api/pms/tasks/sync` — Batch upsert tasks from your PMS
- `POST /api/pms/webhooks` — Receive real-time PMS webhooks (supports `X-PMS-Signature` HMAC-SHA256 verification)

---

## Quick Start (Local MySQL + Redis)

### 1. Setup MySQL Schema & Seed Data
```bash
mysql -u root -p < backend/migrations/001_initial_schema.sql
mysql -u root -p < backend/migrations/002_seed_demo_data.sql
```

### 2. Configure Environment
Copy `.env.example` to `.env` in the project root (or `backend/.env`) and update your local MySQL & Redis credentials:
```bash
cp .env.example backend/.env
```

### 3. Run the Rust AI Engine
Make sure Rust (`cargo`) and your local MySQL & Redis servers are running:
```bash
cd backend
cargo run --release
```
On first boot, the Rust engine connects to MySQL & Redis, trains all 4 neural networks, persists their weights to the `neural_models` table, and listens on `http://127.0.0.1:8080`.

### 4. Run the React + TypeScript Dashboard & Chat-Side UI
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`. Vite proxies `/api/*` directly to `http://127.0.0.1:8080`.

---

## API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Health check for MySQL, Redis & Neural models |
| `POST` | `/api/sessions` | Issue Redis-backed API session token for PMS |
| `GET` | `/api/sessions/me` | Validate current `Bearer` session token |
| `DELETE` | `/api/sessions/me` | Revoke current session token |
| `GET` | `/api/pms/employees` | List active employees |
| `POST` | `/api/pms/attendance/sync` | Batch sync attendance logs (`Bearer` required) |
| `POST` | `/api/pms/tasks/sync` | Batch sync tasks (`Bearer` required) |
| `POST` | `/api/pms/webhooks` | Ingest PMS webhook events |
| `GET` | `/api/analytics/attendance/:id` | Attendance Analysis for employee |
| `GET` | `/api/analytics/productivity/:id` | Productivity Analysis for employee |
| `GET` | `/api/analytics/overview/:id` | Combined Attendance + Productivity + Neural insights (Redis cached) |
| `GET` | `/api/analytics/team` | Team benchmarks & org averages |
| `GET` | `/api/neural/insights/:id` | Neural burnout, forecast, anomaly & coaching alerts |
| `POST` | `/api/neural/train` | Retrain all 4 Rust neural networks & persist weights |
| `GET` | `/api/neural/status` | Neural architectures & last training losses |
| `POST` | `/api/chat/message` | Send chat message to offline Rust Neural Chat Engine |
| `GET` | `/api/chat/history/:session_id` | Retrieve persisted chat history |
