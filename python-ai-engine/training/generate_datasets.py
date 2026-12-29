"""
Generates large realistic example workforce datasets for mass neural network training:
  1. datasets/workforce_training_50000.csv  (50,000 labeled workforce records)
  2. datasets/anomaly_baseline_20000.csv    (20,000 normal behavioral records for Autoencoder)
  3. datasets/laravel_sample_payload.json   (sample multi-period Laravel -> AI Engine request)
"""
import json
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "datasets"
DATA_DIR.mkdir(parents=True, exist_ok=True)


def generate_workforce_dataset(n_samples: int = 50_000, seed: int = 42) -> Path:
    rng = np.random.default_rng(seed)

    # Mix 5 realistic workforce archetypes for rich nonlinear decision boundaries
    archetypes = rng.choice(
        ["star", "steady", "overworked", "disengaged", "fluctuating"],
        size=n_samples,
        p=[0.22, 0.35, 0.18, 0.12, 0.13],
    )

    att = np.zeros(n_samples)
    ot = np.zeros(n_samples)
    late = np.zeros(n_samples)
    early = np.zeros(n_samples)
    overdue = np.zeros(n_samples)
    prod = np.zeros(n_samples)
    qual = np.zeros(n_samples)
    delta = np.zeros(n_samples)

    for idx, arch in enumerate(
        [
            ("star",        (0.92, 1.00), (0.05, 0.30), (0.00, 0.08), (0.00, 0.06), (0.00, 0.15), (0.84, 0.99), (0.86, 0.99), (0.52, 0.85)),
            ("steady",      (0.82, 0.96), (0.00, 0.25), (0.02, 0.18), (0.00, 0.12), (0.00, 0.30), (0.68, 0.88), (0.74, 0.92), (0.42, 0.62)),
            ("overworked",  (0.80, 0.98), (0.55, 1.00), (0.10, 0.40), (0.05, 0.25), (0.30, 0.95), (0.52, 0.82), (0.58, 0.84), (0.15, 0.48)),
            ("disengaged",  (0.45, 0.78), (0.00, 0.15), (0.30, 0.85), (0.25, 0.75), (0.40, 1.00), (0.28, 0.62), (0.42, 0.74), (0.12, 0.45)),
            ("fluctuating", (0.65, 0.95), (0.10, 0.70), (0.05, 0.45), (0.05, 0.40), (0.10, 0.70), (0.45, 0.90), (0.55, 0.92), (0.20, 0.80)),
        ]
    ):
        name, r_att, r_ot, r_late, r_early, r_ov, r_prod, r_qual, r_delta = arch
        mask = archetypes == name
        c = int(mask.sum())
        att[mask] = rng.uniform(*r_att, c)
        ot[mask] = rng.uniform(*r_ot, c)
        late[mask] = rng.uniform(*r_late, c)
        early[mask] = rng.uniform(*r_early, c)
        overdue[mask] = rng.uniform(*r_ov, c)
        prod[mask] = rng.uniform(*r_prod, c)
        qual[mask] = rng.uniform(*r_qual, c)
        delta[mask] = rng.uniform(*r_delta, c)

    # Nonlinear ground-truth targets with realistic noise
    burnout_risk = np.clip(
        0.34 * ot
        + 0.25 * overdue
        + 0.16 * late
        + 0.14 * (1.0 - att)
        + 0.22 * np.maximum(0.0, 0.50 - delta)
        + 0.10 * (ot * overdue)  # interaction effect: overtime + overdue amplifies burnout
        + rng.normal(0.0, 0.025, n_samples),
        0.03,
        0.98,
    )

    trend = (delta - 0.50) * 0.20
    fatigue_drag = np.maximum(0.0, burnout_risk - 0.55) * 0.22

    forecast_day = np.clip(prod + trend * 0.45 - overdue * 0.05 - fatigue_drag * 0.3 + rng.normal(0, 0.02, n_samples), 0.15, 0.99)
    forecast_week = np.clip(prod + trend * 0.90 - overdue * 0.08 - fatigue_drag * 0.6 + rng.normal(0, 0.025, n_samples), 0.15, 0.99)
    forecast_month = np.clip(prod + trend * 1.35 - overdue * 0.12 - fatigue_drag * 0.9 + rng.normal(0, 0.03, n_samples), 0.15, 0.99)
    forecast_year = np.clip(prod + trend * 1.60 - overdue * 0.14 - fatigue_drag * 1.2 + rng.normal(0, 0.035, n_samples), 0.15, 0.99)
    deadline_prob = np.clip(
        0.42 * prod + 0.26 * att + 0.24 * (1.0 - overdue) + 0.08 * qual - 0.10 * late + rng.normal(0, 0.02, n_samples),
        0.10,
        0.99,
    )

    df = pd.DataFrame(
        {
            "archetype": archetypes,
            "attendance_rate": np.round(att, 4),
            "overtime_ratio": np.round(ot, 4),
            "late_ratio": np.round(late, 4),
            "early_ratio": np.round(early, 4),
            "overdue_norm": np.round(overdue, 4),
            "productivity_norm": np.round(prod, 4),
            "quality_norm": np.round(qual, 4),
            "delta_norm": np.round(delta, 4),
            "target_burnout_risk": np.round(burnout_risk, 4),
            "target_forecast_day": np.round(forecast_day, 4),
            "target_forecast_week": np.round(forecast_week, 4),
            "target_forecast_month": np.round(forecast_month, 4),
            "target_forecast_year": np.round(forecast_year, 4),
            "target_deadline_prob": np.round(deadline_prob, 4),
        }
    )

    out_path = DATA_DIR / "workforce_training_50000.csv"
    df.to_csv(out_path, index=False)
    print(f"[Dataset] Saved {len(df):,} workforce training rows -> {out_path}")
    return out_path


def generate_anomaly_baseline_dataset(n_samples: int = 20_000, seed: int = 101) -> Path:
    rng = np.random.default_rng(seed)
    avg_hours = np.clip(rng.normal(0.68, 0.05, n_samples), 0.54, 0.84)
    att_rate = np.clip(rng.normal(0.92, 0.04, n_samples), 0.80, 1.00)
    punct = np.clip(rng.normal(0.89, 0.05, n_samples), 0.74, 1.00)
    prod = np.clip(rng.normal(0.84, 0.06, n_samples), 0.68, 0.99)
    eff = np.clip(rng.normal(0.85, 0.06, n_samples), 0.70, 0.99)
    dl = np.clip(rng.normal(0.88, 0.05, n_samples), 0.74, 1.00)

    df = pd.DataFrame(
        {
            "avg_hours_norm": np.round(avg_hours, 4),
            "attendance_rate": np.round(att_rate, 4),
            "punctuality_norm": np.round(punct, 4),
            "productivity_norm": np.round(prod, 4),
            "efficiency_norm": np.round(eff, 4),
            "deadline_norm": np.round(dl, 4),
        }
    )

    out_path = DATA_DIR / "anomaly_baseline_20000.csv"
    df.to_csv(out_path, index=False)
    print(f"[Dataset] Saved {len(df):,} anomaly baseline rows -> {out_path}")
    return out_path


def generate_laravel_sample_payload() -> Path:
    today = date(2026, 12, 28)
    logs = []
    tasks = []
    rng = np.random.default_rng(7)

    # 60 working days across 3 months so daily/weekly/monthly/yearly reports all populate richly
    for i in range(60, 0, -1):
        d = today - timedelta(days=i)
        if d.weekday() >= 5:
            continue
        roll = rng.random()
        if roll < 0.05:
            logs.append({"work_date": d.isoformat(), "status": "leave", "worked_hours": 0.0, "leave_type": "Casual"})
        elif roll < 0.08:
            logs.append({"work_date": d.isoformat(), "status": "absent", "worked_hours": 0.0})
        elif roll < 0.13:
            logs.append({"work_date": d.isoformat(), "status": "half_day", "worked_hours": 4.3, "is_early_logout": True, "early_logout_minutes": 240})
        else:
            late = bool(rng.random() < 0.18)
            hrs = round(float(rng.uniform(7.5, 9.6)), 2)
            logs.append(
                {
                    "work_date": d.isoformat(),
                    "status": "present",
                    "worked_hours": hrs,
                    "is_late_login": late,
                    "late_minutes": int(rng.integers(16, 42)) if late else 0,
                    "is_early_logout": hrs < 7.8,
                    "early_logout_minutes": 20 if hrs < 7.8 else 0,
                }
            )

    for idx in range(1, 26):
        due_day = today - timedelta(days=max(0, 52 - idx * 2))
        if idx <= 20:
            est = round(float(rng.uniform(3.0, 7.0)), 1)
            act = round(est * float(rng.uniform(0.82, 1.15)), 1)
            comp_day = due_day - timedelta(days=int(rng.integers(0, 2)))
            tasks.append(
                {
                    "id": f"LAR-TSK-{idx:03d}",
                    "project_id": f"PRJ-{(idx % 3) + 1}",
                    "title": f"Laravel Module Feature #{idx}",
                    "priority": "high" if idx % 3 == 0 else "medium",
                    "status": "completed",
                    "estimated_hours": est,
                    "actual_hours": act,
                    "quality_score": round(float(rng.uniform(82.0, 97.5)), 1),
                    "due_date": datetime.combine(due_day, datetime.min.time()).isoformat(),
                    "completed_at": datetime.combine(comp_day, datetime.min.time()).isoformat(),
                }
            )
        elif idx <= 23:
            tasks.append(
                {
                    "id": f"LAR-TSK-{idx:03d}",
                    "project_id": "PRJ-1",
                    "title": f"Upcoming Sprint Task #{idx}",
                    "priority": "medium",
                    "status": "pending",
                    "estimated_hours": 4.0,
                    "actual_hours": 1.0,
                    "due_date": datetime.combine(today + timedelta(days=idx - 19), datetime.min.time()).isoformat(),
                }
            )
        else:
            tasks.append(
                {
                    "id": f"LAR-TSK-{idx:03d}",
                    "project_id": "PRJ-2",
                    "title": f"Overdue Deliverable #{idx}",
                    "priority": "critical",
                    "status": "overdue",
                    "estimated_hours": 5.0,
                    "actual_hours": 2.5,
                    "due_date": datetime.combine(today - timedelta(days=2), datetime.min.time()).isoformat(),
                }
            )

    payload = {
        "employee": {
            "id": "LAR-EMP-101",
            "full_name": "Arjun Menon",
            "email": "arjun@company.com",
            "department": "Engineering",
            "role": "Senior Developer",
            "daily_capacity_hours": 8.0,
        },
        "attendance_logs": logs,
        "tasks": tasks,
        "periods": ["daily", "weekly", "monthly", "yearly"],
    }

    out_path = DATA_DIR / "laravel_sample_payload.json"
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"[Dataset] Saved Laravel sample payload ({len(logs)} logs, {len(tasks)} tasks) -> {out_path}")
    return out_path


if __name__ == "__main__":
    generate_workforce_dataset(50_000)
    generate_anomaly_baseline_dataset(20_000)
    generate_laravel_sample_payload()
