"""Validated inference helpers for the trained queue-wait model."""

from __future__ import annotations

import joblib
import pandas as pd

from src.config import DAYS, FEATURE_COLUMNS, LOCATIONS, MODEL_PATH, TIME_SLOTS


def load_model_bundle() -> dict:
    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            "The trained model is missing. Run `python -m src.train_model` first."
        )
    return joblib.load(MODEL_PATH)


def validate_inputs(values: dict) -> dict:
    cleaned = dict(values)
    for field in ("queue_length", "active_counters", "priority_customers"):
        try:
            numeric_value = float(cleaned[field])
            number = int(numeric_value)
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError(f"{field.replace('_', ' ').capitalize()} must be a whole number.") from error
        if numeric_value != number:
            raise ValueError(f"{field.replace('_', ' ').capitalize()} must be a whole number.")
        if number < 0:
            raise ValueError(f"{field.replace('_', ' ').capitalize()} cannot be negative.")
        cleaned[field] = number
    if cleaned["active_counters"] < 1:
        raise ValueError("At least one active counter is required.")
    if cleaned["priority_customers"] > cleaned["queue_length"]:
        raise ValueError("Priority customers cannot exceed the queue length.")
    try:
        service_time = float(cleaned["average_service_time"])
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError("Average service time must be a positive number.") from error
    if not 0 < service_time <= 180:
        raise ValueError("Average service time must be greater than 0 and no more than 180 minutes.")
    cleaned["average_service_time"] = service_time
    missing = [field for field in FEATURE_COLUMNS if field not in cleaned]
    if missing:
        raise ValueError(f"Missing prediction fields: {', '.join(missing)}")
    if cleaned["location_type"] not in LOCATIONS:
        raise ValueError("Choose a supported service location.")
    if cleaned["day_of_week"] not in DAYS:
        raise ValueError("Choose a valid day of the week.")
    if cleaned["time_slot"] not in TIME_SLOTS:
        raise ValueError("Choose a valid time slot.")
    return cleaned


def predict_wait(values: dict, bundle: dict | None = None) -> dict:
    cleaned = validate_inputs(values)
    bundle = load_model_bundle() if bundle is None else bundle
    features = pd.DataFrame([{field: cleaned[field] for field in FEATURE_COLUMNS}])
    model = bundle["model"]
    prediction = max(0.0, float(model.predict(features)[0]))
    margin = max(1.0, float(bundle.get("uncertainty_minutes", 1.0)))

    return {
        "waiting_time": round(prediction, 1),
        "lower_bound": round(max(0.0, prediction - margin), 1),
        "upper_bound": round(prediction + margin, 1),
        "model_name": bundle["model_name"],
    }


def congestion_level(queue_length: int, active_counters: int) -> str:
    per_counter = queue_length / max(1, active_counters)
    if per_counter < 3:
        return "Low"
    if per_counter < 7:
        return "Medium"
    return "High"
