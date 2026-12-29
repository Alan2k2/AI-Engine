import json
from pathlib import Path
import numpy as np

from app.schemas import AttendanceReport, ProductivityReport

MODEL_DIR = Path(__file__).resolve().parent.parent.parent / "saved_models"

try:
    import tensorflow as tf
    from tensorflow import keras

    TF_AVAILABLE = True
except Exception:
    tf = None
    keras = None
    TF_AVAILABLE = False


class WorkforceNeuralSuite:
    """
    TensorFlow/Keras neural suite:
      1. BurnoutRiskMLP (deep 8 -> 64 -> 32 -> 16 -> 1 when mass-trained)
      2. MultiHorizonForecastMLP (deep 8 -> 64 -> 32 -> 16 -> 5: day, week, month, year, deadline prob)
      3. BehavioralAnomalyAutoencoder (deep 6 -> 16 -> 8 -> 3 -> 8 -> 16 -> 6)
    Loads mass-trained .keras models from saved_models/ automatically if present;
    otherwise trains lightweight models in memory or falls back to vectorized NumPy.
    """

    def __init__(self) -> None:
        self.engine_name = "tensorflow-keras" if TF_AVAILABLE else "numpy-mlp-fallback"
        self.burnout_model = None
        self.forecast_model = None
        self.anomaly_model = None
        self.training_metrics: dict | None = None
        self.is_trained = False

        if TF_AVAILABLE:
            if not self._load_saved_models():
                self._build_and_train_tf()

    def _load_saved_models(self) -> bool:
        b_path = MODEL_DIR / "burnout_risk_model.keras"
        f_path = MODEL_DIR / "productivity_forecast_model.keras"
        a_path = MODEL_DIR / "anomaly_autoencoder.keras"
        m_path = MODEL_DIR / "training_metrics.json"
        if b_path.exists() and f_path.exists() and a_path.exists():
            try:
                self.burnout_model = keras.models.load_model(b_path)
                self.forecast_model = keras.models.load_model(f_path)
                self.anomaly_model = keras.models.load_model(a_path)
                if m_path.exists():
                    self.training_metrics = json.loads(m_path.read_text(encoding="utf-8"))
                self.engine_name = "tensorflow-keras-mass-trained"
                self.is_trained = True
                return True
            except Exception:
                return False
        return False

    def _generate_training_data(self) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        rng = np.random.default_rng(42)
        n = 600
        att = rng.uniform(0.55, 1.0, n)
        ot = rng.uniform(0.0, 1.0, n)
        late = rng.uniform(0.0, 0.7, n)
        early = rng.uniform(0.0, 0.5, n)
        overdue = rng.uniform(0.0, 1.0, n)
        prod = np.clip(0.95 - late * 0.25 - overdue * 0.28 - (1.0 - att) * 0.25 + rng.normal(0, 0.04, n), 0.25, 0.99)
        qual = np.clip(0.92 - overdue * 0.20 - ot * 0.12 + rng.normal(0, 0.04, n), 0.35, 0.99)
        delta = np.clip(0.52 - ot * 0.22 - overdue * 0.20 + rng.normal(0, 0.08, n), 0.1, 0.9)

        X_wf = np.column_stack([att, ot, late, early, overdue, prod, qual, delta]).astype(np.float32)

        y_burnout = np.clip(
            ot * 0.34 + overdue * 0.26 + late * 0.18 + (1.0 - att) * 0.16 + np.maximum(0.0, 0.5 - delta) * 0.25,
            0.04,
            0.97,
        ).reshape(-1, 1).astype(np.float32)

        trend = (delta - 0.5) * 0.18
        f_day = np.clip(prod + trend * 0.5 - overdue * 0.05, 0.2, 0.99)
        f_week = np.clip(prod + trend * 1.0 - overdue * 0.08, 0.2, 0.99)
        f_month = np.clip(prod + trend * 1.4 - overdue * 0.12, 0.2, 0.99)
        f_year = np.clip(prod + trend * 1.7 - overdue * 0.14 - ot * 0.08, 0.2, 0.99)
        dl_prob = np.clip(0.45 * prod + 0.30 * att + 0.25 * (1.0 - overdue), 0.15, 0.99)
        y_forecast = np.column_stack([f_day, f_week, f_month, f_year, dl_prob]).astype(np.float32)

        # Normal baseline patterns for Autoencoder
        m = 400
        n_hrs = rng.uniform(0.60, 0.78, m)
        n_att = rng.uniform(0.84, 1.0, m)
        n_punct = rng.uniform(0.78, 1.0, m)
        n_prod = rng.uniform(0.72, 0.96, m)
        n_eff = rng.uniform(0.75, 0.98, m)
        n_dl = rng.uniform(0.78, 1.0, m)
        X_norm = np.column_stack([n_hrs, n_att, n_punct, n_prod, n_eff, n_dl]).astype(np.float32)

        return X_wf, y_burnout, y_forecast, X_norm

    def _build_and_train_tf(self) -> None:
        X_wf, y_burnout, y_forecast, X_norm = self._generate_training_data()

        self.burnout_model = keras.Sequential(
            [
                keras.layers.Input(shape=(8,)),
                keras.layers.Dense(16, activation="relu"),
                keras.layers.Dense(8, activation="relu"),
                keras.layers.Dense(1, activation="sigmoid"),
            ]
        )
        self.burnout_model.compile(optimizer="adam", loss="mse")
        self.burnout_model.fit(X_wf, y_burnout, epochs=25, batch_size=32, verbose=0)

        self.forecast_model = keras.Sequential(
            [
                keras.layers.Input(shape=(8,)),
                keras.layers.Dense(24, activation="relu"),
                keras.layers.Dense(12, activation="relu"),
                keras.layers.Dense(5, activation="sigmoid"),
            ]
        )
        self.forecast_model.compile(optimizer="adam", loss="mse")
        self.forecast_model.fit(X_wf, y_forecast, epochs=25, batch_size=32, verbose=0)

        self.anomaly_model = keras.Sequential(
            [
                keras.layers.Input(shape=(6,)),
                keras.layers.Dense(4, activation="relu"),
                keras.layers.Dense(2, activation="relu"),
                keras.layers.Dense(4, activation="relu"),
                keras.layers.Dense(6, activation="sigmoid"),
            ]
        )
        self.anomaly_model.compile(optimizer="adam", loss="mse")
        self.anomaly_model.fit(X_norm, X_norm, epochs=30, batch_size=32, verbose=0)
        self.is_trained = True

    def retrain(self) -> dict[str, str]:
        if TF_AVAILABLE:
            self._build_and_train_tf()
        return {"status": "trained", "engine": self.engine_name}

    def predict(
        self, attendance: AttendanceReport, productivity: ProductivityReport
    ) -> dict[str, float | bool | str]:
        total_days = max(1, attendance.total_working_days)
        wf_vec = np.array(
            [
                [
                    np.clip(attendance.attendance_rate_pct / 100.0, 0.0, 1.0),
                    np.clip(attendance.overtime_hours / (total_days * 2.5), 0.0, 1.0),
                    np.clip(attendance.late_login_count / total_days, 0.0, 1.0),
                    np.clip(attendance.early_logout_count / total_days, 0.0, 1.0),
                    np.clip(productivity.overdue_tasks / 5.0, 0.0, 1.0),
                    np.clip(productivity.period_productivity_score / 100.0, 0.0, 1.0),
                    np.clip(productivity.task_quality / 100.0, 0.0, 1.0),
                    np.clip((productivity.daily_productivity_change + 25.0) / 50.0, 0.0, 1.0),
                ]
            ],
            dtype=np.float32,
        )

        anom_vec = np.array(
            [
                [
                    np.clip(attendance.average_daily_working_hours / 12.0, 0.0, 1.0),
                    np.clip(attendance.attendance_rate_pct / 100.0, 0.0, 1.0),
                    np.clip(attendance.punctuality_score / 100.0, 0.0, 1.0),
                    np.clip(productivity.period_productivity_score / 100.0, 0.0, 1.0),
                    np.clip(productivity.time_efficiency / 100.0, 0.0, 1.0),
                    np.clip(productivity.deadline_performance / 100.0, 0.0, 1.0),
                ]
            ],
            dtype=np.float32,
        )

        if TF_AVAILABLE and self.burnout_model is not None:
            burnout_pct = round(float(self.burnout_model.predict(wf_vec, verbose=0)[0][0]) * 100.0, 2)
            fc = self.forecast_model.predict(wf_vec, verbose=0)[0]
            recon = self.anomaly_model.predict(anom_vec, verbose=0)[0]
            rmse = float(np.sqrt(np.mean((anom_vec[0] - recon) ** 2)))
            anomaly_score = round(min(100.0, rmse * 100.0), 2)
            f_day, f_week, f_month, f_year, dl_prob = [round(float(v) * 100.0, 2) for v in fc]
        else:
            att, ot, late, _, overdue, prod, _, delta = wf_vec[0]
            burnout_pct = round(
                float(np.clip((ot * 0.35 + overdue * 0.28 + late * 0.18 + (1.0 - att) * 0.19) * 100.0, 5.0, 96.0)),
                2,
            )
            trend = (delta - 0.5) * 16.0
            base = prod * 100.0
            f_day = round(float(np.clip(base + trend * 0.4, 20.0, 99.0)), 2)
            f_week = round(float(np.clip(base + trend * 0.9 - overdue * 6.0, 20.0, 99.0)), 2)
            f_month = round(float(np.clip(base + trend * 1.3 - overdue * 9.0, 20.0, 99.0)), 2)
            f_year = round(float(np.clip(base + trend * 1.5 - ot * 7.0, 20.0, 99.0)), 2)
            dl_prob = round(float(np.clip((0.45 * prod + 0.30 * att + 0.25 * (1.0 - overdue)) * 100.0, 15.0, 99.0)), 2)
            baseline = np.array([0.68, 0.92, 0.88, 0.84, 0.86, 0.88])
            anomaly_score = round(float(np.sqrt(np.mean((anom_vec[0] - baseline) ** 2)) * 100.0), 2)

        burnout_level = (
            "critical"
            if burnout_pct >= 70.0
            else "high"
            if burnout_pct >= 50.0
            else "moderate"
            if burnout_pct >= 30.0
            else "low"
        )

        return {
            "engine": self.engine_name,
            "burnout_risk_pct": burnout_pct,
            "burnout_level": burnout_level,
            "forecast_next_day_score": f_day,
            "forecast_next_week_score": f_week,
            "forecast_next_month_score": f_month,
            "forecast_next_year_score": f_year,
            "deadline_hit_probability_pct": dl_prob,
            "anomaly_score": anomaly_score,
            "anomaly_detected": anomaly_score >= 22.0,
        }


neural_suite = WorkforceNeuralSuite()
