"""Generate and validate the clearly labelled simulated queue dataset."""

from __future__ import annotations

from datetime import datetime, timedelta

import numpy as np
import pandas as pd

from src.config import DATA_DIR, DATASET_PATH, DAYS, LOCATIONS, TIME_SLOTS

LOCATION_LOAD = {
    "College Office": 1.12,
    "Canteen": 1.28,
    "Hospital": 1.18,
    "Bank": 0.94,
}
DAY_LOAD = {
    "Monday": 1.18,
    "Tuesday": 1.05,
    "Wednesday": 0.98,
    "Thursday": 1.08,
    "Friday": 1.16,
    "Saturday": 0.9,
    "Sunday": 0.78,
}
SLOT_LOAD = {"Morning": 1.16, "Midday": 1.3, "Afternoon": 1.0, "Evening": 0.84}


def _simulated_wait(
    location: str,
    queue_length: int,
    active_counters: int,
    average_service_time: float,
    day: str,
    slot: str,
    priority_customers: int,
    rng: np.random.Generator,
) -> float:
    """Simulate waiting using queue workload, parallel service capacity, and context."""
    effective_queue = max(0, queue_length - priority_customers * 0.35)
    congestion = 1 + 0.012 * max(0, effective_queue / active_counters - 3)
    workload = effective_queue * average_service_time / active_counters
    contextual_load = (
        LOCATION_LOAD[location] + DAY_LOAD[day] + SLOT_LOAD[slot]
    ) / 3
    wait = workload * contextual_load * congestion
    return round(max(0.0, wait + rng.normal(0, max(0.8, wait * 0.045))), 1)


def generate_dataset(
    row_count: int = 1800, seed: int = 42, output_path=DATASET_PATH
) -> pd.DataFrame:
    """Create reproducible simulated observations and save them as a CSV."""
    if row_count < 100:
        raise ValueError("Generate at least 100 rows for a useful model evaluation.")

    rng = np.random.default_rng(seed)
    now = datetime.now().astimezone().replace(second=0, microsecond=0)
    rows = []
    for _ in range(row_count):
        created_at = now - timedelta(
            days=int(rng.integers(0, 90)),
            hours=int(rng.integers(7, 13)),
            minutes=int(rng.integers(0, 60)),
        )
        location = str(rng.choice(LOCATIONS))
        queue_length = int(rng.integers(0, 46))
        active_counters = int(rng.integers(1, 7))
        average_service_time = round(float(rng.uniform(2.0, 15.0)), 1)
        day = DAYS[created_at.weekday()]
        hour = created_at.hour
        slot = (
            "Morning"
            if hour < 11
            else "Midday"
            if hour < 14
            else "Afternoon"
            if hour < 17
            else "Evening"
        )
        priority_customers = int(rng.integers(0, min(5, queue_length + 1)))
        rows.append(
            {
                "location_type": location,
                "queue_length": queue_length,
                "active_counters": active_counters,
                "average_service_time": average_service_time,
                "day_of_week": day,
                "time_slot": slot,
                "priority_customers": priority_customers,
                "actual_waiting_time": _simulated_wait(
                    location,
                    queue_length,
                    active_counters,
                    average_service_time,
                    day,
                    slot,
                    priority_customers,
                    rng,
                ),
                "created_at": created_at.isoformat(timespec="seconds"),
                "is_simulated": True,
            }
        )

    dataset = pd.DataFrame(rows)
    output_path = output_path
    output_path.parent.mkdir(parents=True, exist_ok=True)
    dataset.to_csv(output_path, index=False)
    return dataset


def load_dataset(path=DATASET_PATH) -> pd.DataFrame:
    """Load a dataset and fail clearly when required columns are absent."""
    if not path.exists():
        return generate_dataset()

    data = pd.read_csv(path)
    required = {
        "location_type",
        "queue_length",
        "active_counters",
        "average_service_time",
        "day_of_week",
        "time_slot",
        "priority_customers",
        "actual_waiting_time",
    }
    missing = required.difference(data.columns)
    if missing:
        raise ValueError(f"Dataset is missing required columns: {', '.join(sorted(missing))}")
    return data


if __name__ == "__main__":
    generated = generate_dataset()
    print(f"Generated {len(generated)} simulated rows at {DATASET_PATH}")
