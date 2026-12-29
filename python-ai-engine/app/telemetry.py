from collections import defaultdict, deque
from datetime import datetime, timezone
import threading
import uuid
from typing import Any, Optional

import numpy as np


class AITelemetry:
    """Thread-safe in-memory AI observability store for accuracy, success rate, latency, and failure logs."""

    def __init__(self, max_logs: int = 250) -> None:
        self._lock = threading.Lock()
        self._logs: deque[dict[str, Any]] = deque(maxlen=max_logs)
        self._latencies: deque[float] = deque(maxlen=1000)
        self.total_requests: int = 0
        self.success_count: int = 0
        self.failure_count: int = 0
        self._endpoints: dict[str, dict[str, Any]] = defaultdict(
            lambda: {"calls": 0, "success": 0, "failures": 0, "total_ms": 0.0}
        )
        self.last_diagnostics: Optional[dict[str, Any]] = None

    def log_event(
        self,
        *,
        level: str,
        category: str,
        endpoint: str,
        status_code: int,
        latency_ms: float,
        message: str,
        error_detail: Optional[str] = None,
    ) -> dict[str, Any]:
        entry = {
            "id": f"log_{uuid.uuid4().hex[:10]}",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": level.upper(),  # INFO | WARN | ERROR
            "category": category,    # inference | training | vision | chat | auth | system
            "endpoint": endpoint,
            "status_code": status_code,
            "latency_ms": round(latency_ms, 2),
            "message": message,
            "error_detail": error_detail,
        }
        with self._lock:
            self._logs.appendleft(entry)
        return entry

    def record_http_call(
        self,
        endpoint: str,
        status_code: int,
        latency_ms: float,
        error_detail: Optional[str] = None,
    ) -> None:
        is_ok = 200 <= status_code < 400
        if endpoint.startswith("/api/v1/analyze"):
            category = "inference"
        elif endpoint.startswith("/api/v1/enterprise"):
            category = "enterprise"
        elif endpoint.startswith("/api/v1/automation") or endpoint.startswith("/api/v1/agent"):
            category = "automation"
        elif endpoint.startswith("/api/v1/mail"):
            category = "mail"
        elif endpoint.startswith("/api/v1/chat"):
            category = "chat"
        elif endpoint.startswith("/api/v1/vision"):
            category = "vision"
        elif "training" in endpoint or "datasets" in endpoint or "neural" in endpoint:
            category = "training"
        elif "sessions" in endpoint:
            category = "auth"
        else:
            category = "system"

        with self._lock:
            self.total_requests += 1
            if is_ok:
                self.success_count += 1
            else:
                self.failure_count += 1
            self._latencies.append(latency_ms)

            ep = self._endpoints[endpoint]
            ep["calls"] += 1
            ep["total_ms"] += latency_ms
            if is_ok:
                ep["success"] += 1
            else:
                ep["failures"] += 1

        level = "INFO" if is_ok else ("WARN" if status_code in (401, 403, 404, 409) else "ERROR")
        msg = (
            f"{endpoint} succeeded ({status_code}) in {latency_ms:.1f} ms"
            if is_ok
            else f"{endpoint} FAILED ({status_code}) in {latency_ms:.1f} ms"
        )
        self.log_event(
            level=level,
            category=category,
            endpoint=endpoint,
            status_code=status_code,
            latency_ms=latency_ms,
            message=msg,
            error_detail=error_detail,
        )

    def get_logs(self, level: str = "ALL", category: str = "ALL", limit: int = 100) -> list[dict[str, Any]]:
        with self._lock:
            items = list(self._logs)
        if level != "ALL":
            if level == "FAILURES":
                items = [x for x in items if x["level"] in ("ERROR", "WARN") or x["status_code"] >= 400]
            else:
                items = [x for x in items if x["level"] == level.upper()]
        if category != "ALL":
            items = [x for x in items if x["category"] == category.lower()]
        return items[:limit]

    def clear_logs(self) -> None:
        with self._lock:
            self._logs.clear()

    def snapshot(self, training_metrics: Optional[dict[str, Any]]) -> dict[str, Any]:
        with self._lock:
            total = self.total_requests
            succ = self.success_count
            fail = self.failure_count
            lats = list(self._latencies)
            ep_rows = []
            for ep_name, stats in sorted(self._endpoints.items()):
                calls = stats["calls"]
                ep_rows.append(
                    {
                        "endpoint": ep_name,
                        "calls": calls,
                        "success": stats["success"],
                        "failures": stats["failures"],
                        "success_rate_pct": round((stats["success"] / calls) * 100.0, 2) if calls else 100.0,
                        "avg_latency_ms": round(stats["total_ms"] / calls, 2) if calls else 0.0,
                    }
                )

        success_rate = round((succ / total) * 100.0, 2) if total > 0 else 100.0
        failure_rate = round((fail / total) * 100.0, 2) if total > 0 else 0.0
        avg_lat = round(float(np.mean(lats)), 2) if lats else 0.0
        p95_lat = round(float(np.percentile(lats, 95)), 2) if lats else 0.0
        max_lat = round(float(np.max(lats)), 2) if lats else 0.0

        # Compute human-readable Model Accuracy % from validation MAE (100 - val_mae*100)
        model_accuracy = {}
        overall_accuracy = 0.0
        if training_metrics and "models" in training_metrics:
            accs = []
            for name, m in training_metrics["models"].items():
                mae = float(m.get("val_mae", 0.0))
                mse = float(m.get("val_mse", 0.0))
                acc_pct = round(max(0.0, min(100.0, (1.0 - mae) * 100.0)), 2)
                accs.append(acc_pct)
                model_accuracy[name] = {
                    "accuracy_pct": acc_pct,
                    "val_mae": mae,
                    "val_mse": mse,
                    "epochs_run": m.get("epochs_run", 0),
                    "file": m.get("file", ""),
                }
            if accs:
                overall_accuracy = round(float(np.mean(accs)), 2)

        return {
            "total_requests": total,
            "success_count": succ,
            "failure_count": fail,
            "success_rate_pct": success_rate,
            "failure_rate_pct": failure_rate,
            "avg_latency_ms": avg_lat,
            "p95_latency_ms": p95_lat,
            "max_latency_ms": max_lat,
            "overall_model_accuracy_pct": overall_accuracy,
            "models": model_accuracy,
            "endpoints": ep_rows,
            "last_diagnostics": self.last_diagnostics,
        }


telemetry = AITelemetry()
