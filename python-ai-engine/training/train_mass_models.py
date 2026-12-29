"""
Mass Neural Network Training Pipeline (TensorFlow / Keras + Pandas + NumPy).
Supports both CLI execution and background Admin API execution with custom
sample counts, epochs, batch size, uploaded CSV datasets, and live progress callbacks.
"""
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional

import numpy as np
import pandas as pd
import tensorflow as tf
from tensorflow import keras

TRAINING_DIR = Path(__file__).resolve().parent
if str(TRAINING_DIR) not in sys.path:
    sys.path.insert(0, str(TRAINING_DIR))

from generate_datasets import (  # noqa: E402
    DATA_DIR,
    generate_anomaly_baseline_dataset,
    generate_laravel_sample_payload,
    generate_workforce_dataset,
)

ROOT = TRAINING_DIR.parent
MODEL_DIR = ROOT / "saved_models"
MODEL_DIR.mkdir(parents=True, exist_ok=True)


def run_mass_training(
    workforce_samples: int = 50_000,
    anomaly_samples: int = 20_000,
    epochs: int = 20,
    batch_size: int = 256,
    regenerate_datasets: bool = False,
    workforce_csv_override: Optional[Path] = None,
    anomaly_csv_override: Optional[Path] = None,
    progress_cb: Optional[Callable[[str, int], None]] = None,
) -> dict:
    def report_progress(stage: str, pct: int) -> None:
        if progress_cb:
            progress_cb(stage, pct)

    t0 = time.time()
    report_progress("Preparing datasets...", 5)

    wf_csv = workforce_csv_override or (DATA_DIR / "workforce_training_50000.csv")
    anom_csv = anomaly_csv_override or (DATA_DIR / "anomaly_baseline_20000.csv")

    if regenerate_datasets or not wf_csv.exists():
        wf_csv = generate_workforce_dataset(workforce_samples)
    if regenerate_datasets or not anom_csv.exists():
        anom_csv = generate_anomaly_baseline_dataset(anomaly_samples)
    if not (DATA_DIR / "laravel_sample_payload.json").exists():
        generate_laravel_sample_payload()

    report_progress("Loading CSV datasets into NumPy/Pandas...", 15)
    df_wf = pd.read_csv(wf_csv)
    df_anom = pd.read_csv(anom_csv)

    wf_features = [
        "attendance_rate",
        "overtime_ratio",
        "late_ratio",
        "early_ratio",
        "overdue_norm",
        "productivity_norm",
        "quality_norm",
        "delta_norm",
    ]
    X_wf = df_wf[wf_features].to_numpy(dtype=np.float32)
    y_burnout = df_wf[["target_burnout_risk"]].to_numpy(dtype=np.float32)
    y_forecast = df_wf[
        [
            "target_forecast_day",
            "target_forecast_week",
            "target_forecast_month",
            "target_forecast_year",
            "target_deadline_prob",
        ]
    ].to_numpy(dtype=np.float32)
    X_anom = df_anom[
        [
            "avg_hours_norm",
            "attendance_rate",
            "punctuality_norm",
            "productivity_norm",
            "efficiency_norm",
            "deadline_norm",
        ]
    ].to_numpy(dtype=np.float32)

    make_callbacks = lambda: [
        keras.callbacks.EarlyStopping(monitor="val_loss", patience=4, restore_best_weights=True),
        keras.callbacks.ReduceLROnPlateau(monitor="val_loss", factor=0.5, patience=2, min_lr=1e-4),
    ]

    # 1. Deep Burnout Risk Net
    report_progress(f"Training BurnoutRiskNet ({len(df_wf):,} samples, {epochs} epochs)...", 25)
    burnout_model = keras.Sequential(
        [
            keras.layers.Input(shape=(8,)),
            keras.layers.Dense(64, activation="relu"),
            keras.layers.BatchNormalization(),
            keras.layers.Dropout(0.15),
            keras.layers.Dense(32, activation="relu"),
            keras.layers.Dense(16, activation="relu"),
            keras.layers.Dense(1, activation="sigmoid"),
        ],
        name="burnout_risk_net",
    )
    burnout_model.compile(optimizer=keras.optimizers.Adam(1e-3), loss="mse", metrics=["mae"])
    h_b = burnout_model.fit(
        X_wf,
        y_burnout,
        validation_split=0.2,
        epochs=epochs,
        batch_size=batch_size,
        callbacks=make_callbacks(),
        verbose=0,
    )
    burnout_path = MODEL_DIR / "burnout_risk_model.keras"
    burnout_model.save(burnout_path)

    # 2. Deep Multi-Horizon Productivity Forecaster
    report_progress(f"Training ProductivityForecastNet ({len(df_wf):,} samples, {epochs} epochs)...", 55)
    forecast_model = keras.Sequential(
        [
            keras.layers.Input(shape=(8,)),
            keras.layers.Dense(64, activation="relu"),
            keras.layers.BatchNormalization(),
            keras.layers.Dropout(0.15),
            keras.layers.Dense(32, activation="relu"),
            keras.layers.Dense(16, activation="relu"),
            keras.layers.Dense(5, activation="sigmoid"),
        ],
        name="productivity_forecast_net",
    )
    forecast_model.compile(optimizer=keras.optimizers.Adam(1e-3), loss="mse", metrics=["mae"])
    h_f = forecast_model.fit(
        X_wf,
        y_forecast,
        validation_split=0.2,
        epochs=epochs,
        batch_size=batch_size,
        callbacks=make_callbacks(),
        verbose=0,
    )
    forecast_path = MODEL_DIR / "productivity_forecast_model.keras"
    forecast_model.save(forecast_path)

    # 3. Deep Behavioral Anomaly Autoencoder
    report_progress(f"Training AnomalyAutoencoder ({len(df_anom):,} samples, {epochs} epochs)...", 80)
    anomaly_model = keras.Sequential(
        [
            keras.layers.Input(shape=(6,)),
            keras.layers.Dense(16, activation="relu"),
            keras.layers.Dense(8, activation="relu"),
            keras.layers.Dense(3, activation="relu"),
            keras.layers.Dense(8, activation="relu"),
            keras.layers.Dense(16, activation="relu"),
            keras.layers.Dense(6, activation="sigmoid"),
        ],
        name="behavioral_anomaly_autoencoder",
    )
    anomaly_model.compile(optimizer=keras.optimizers.Adam(1e-3), loss="mse", metrics=["mae"])
    h_a = anomaly_model.fit(
        X_anom,
        X_anom,
        validation_split=0.2,
        epochs=epochs,
        batch_size=batch_size,
        callbacks=make_callbacks(),
        verbose=0,
    )
    anomaly_path = MODEL_DIR / "anomaly_autoencoder.keras"
    anomaly_model.save(anomaly_path)

    elapsed = round(time.time() - t0, 2)
    metrics = {
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "tensorflow_version": tf.__version__,
        "elapsed_seconds": elapsed,
        "datasets": {
            "workforce_samples": int(len(df_wf)),
            "anomaly_baseline_samples": int(len(df_anom)),
            "total_samples": int(len(df_wf) + len(df_anom)),
            "workforce_file": wf_csv.name,
            "anomaly_file": anom_csv.name,
        },
        "models": {
            "burnout_risk_net": {
                "epochs_run": len(h_b.history["val_loss"]),
                "val_mse": round(float(min(h_b.history["val_loss"])), 6),
                "val_mae": round(float(min(h_b.history["val_mae"])), 6),
                "file": burnout_path.name,
            },
            "productivity_forecast_net": {
                "epochs_run": len(h_f.history["val_loss"]),
                "val_mse": round(float(min(h_f.history["val_loss"])), 6),
                "val_mae": round(float(min(h_f.history["val_mae"])), 6),
                "file": forecast_path.name,
            },
            "anomaly_autoencoder": {
                "epochs_run": len(h_a.history["val_loss"]),
                "val_mse": round(float(min(h_a.history["val_loss"])), 6),
                "val_mae": round(float(min(h_a.history["val_mae"])), 6),
                "file": anomaly_path.name,
            },
        },
    }

    metrics_path = MODEL_DIR / "training_metrics.json"
    metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    report_progress(f"Mass training complete in {elapsed}s — models hot-reloaded.", 100)
    return metrics


if __name__ == "__main__":
    res = run_mass_training()
    print(json.dumps(res, indent=2))
