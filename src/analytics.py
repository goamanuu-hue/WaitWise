"""Reusable summaries and recommendations for queue history."""

from datetime import datetime

import pandas as pd

from src.database import get_queue_records


def load_history() -> pd.DataFrame:
    history = get_queue_records()
    if history.empty:
        return history
    history["created_at"] = pd.to_datetime(
        history["created_at"], format="mixed", errors="coerce", utc=True
    ).dt.tz_convert(datetime.now().astimezone().tzinfo)
    history["date"] = history["created_at"].dt.date
    history["hour"] = history["created_at"].dt.hour
    history["waiting_time"] = history["actual_waiting_time"].fillna(
        history["predicted_waiting_time"]
    )
    return history


def best_historical_slot(location: str, minimum_records: int = 5) -> dict | None:
    history = load_history()
    if history.empty:
        return None
    candidates = history[history["location_type"] == location]
    candidates = candidates.dropna(subset=["waiting_time"])
    if candidates.empty:
        return None
    summary = (
        candidates.groupby(["day_of_week", "time_slot"], as_index=False)
        .agg(average_wait=("waiting_time", "mean"), records=("waiting_time", "count"))
    )
    summary = summary[summary["records"] >= minimum_records]
    if summary.empty:
        return None
    best = summary.sort_values(["average_wait", "records"]).iloc[0]
    return {
        "day_of_week": str(best["day_of_week"]),
        "time_slot": str(best["time_slot"]),
        "average_wait": float(best["average_wait"]),
        "records": int(best["records"]),
    }
