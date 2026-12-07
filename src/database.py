"""SQLite persistence for counters and queue observations."""

from __future__ import annotations

import sqlite3
from datetime import datetime

import pandas as pd

from src.config import DATABASE_DIR, DATABASE_PATH, DATASET_PATH, LOCATIONS
from src.data_preprocessing import generate_dataset


def get_connection() -> sqlite3.Connection:
    DATABASE_DIR.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE_PATH, timeout=15)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database() -> None:
    """Create tables and add reproducible sample data only to an empty database."""
    if not DATASET_PATH.exists():
        generate_dataset()

    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS service_counters (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                location_type TEXT NOT NULL,
                counter_name TEXT NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
                queue_length INTEGER NOT NULL DEFAULT 0 CHECK (queue_length >= 0),
                average_service_time REAL NOT NULL DEFAULT 5 CHECK (average_service_time > 0),
                updated_at TEXT NOT NULL,
                UNIQUE(location_type, counter_name)
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS queue_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                location_type TEXT NOT NULL,
                queue_length INTEGER NOT NULL,
                active_counters INTEGER NOT NULL,
                average_service_time REAL NOT NULL,
                day_of_week TEXT NOT NULL,
                time_slot TEXT NOT NULL,
                priority_customers INTEGER NOT NULL DEFAULT 0,
                actual_waiting_time REAL,
                predicted_waiting_time REAL,
                source TEXT NOT NULL DEFAULT 'prediction',
                created_at TEXT NOT NULL
            )
            """
        )
        counter_count = connection.execute(
            "SELECT COUNT(*) FROM service_counters"
        ).fetchone()[0]
        if counter_count == 0:
            now = datetime.now().astimezone().isoformat(timespec="seconds")
            seed_counters = [
                (location, f"Counter {number}", 1, queue, service_time, now)
                for location, counter_values in [
                    ("College Office", [(8, 7.5), (5, 6.0)]),
                    ("Canteen", [(12, 4.0), (9, 4.5)]),
                    ("Hospital", [(7, 11.0), (4, 9.0)]),
                    ("Bank", [(6, 8.0), (3, 7.0)]),
                ]
                for number, (queue, service_time) in enumerate(counter_values, start=1)
            ]
            connection.executemany(
                """
                INSERT INTO service_counters
                (location_type, counter_name, is_active, queue_length, average_service_time, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                seed_counters,
            )

        record_count = connection.execute(
            "SELECT COUNT(*) FROM queue_records"
        ).fetchone()[0]
        if record_count == 0:
            if not DATASET_PATH.exists():
                generate_dataset()
            sample = pd.read_csv(DATASET_PATH)
            rows = []
            for record in sample.to_dict(orient="records"):
                created_at = record.get("created_at")
                if pd.isna(created_at):
                    created_at = datetime.now().astimezone().isoformat(timespec="seconds")
                rows.append(
                    (
                        record["location_type"],
                        int(record["queue_length"]),
                        int(record["active_counters"]),
                        float(record["average_service_time"]),
                        record["day_of_week"],
                        record["time_slot"],
                        int(record["priority_customers"]),
                        float(record["actual_waiting_time"]),
                        None,
                        "simulated",
                        str(created_at),
                    )
                )
            connection.executemany(
                """
                INSERT INTO queue_records
                (location_type, queue_length, active_counters, average_service_time,
                 day_of_week, time_slot, priority_customers, actual_waiting_time,
                 predicted_waiting_time, source, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                rows,
            )


def get_counters() -> pd.DataFrame:
    with get_connection() as connection:
        return pd.read_sql_query(
            "SELECT * FROM service_counters ORDER BY location_type, counter_name",
            connection,
        )


def add_counter(location: str, name: str, service_time: float) -> None:
    clean_name = name.strip()
    if location not in LOCATIONS:
        raise ValueError("Choose a supported service location.")
    if not clean_name:
        raise ValueError("Enter a name for the counter.")
    if not 0 < service_time <= 180:
        raise ValueError("Service time must be greater than 0 and no more than 180 minutes.")
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO service_counters
            (location_type, counter_name, is_active, queue_length, average_service_time, updated_at)
            VALUES (?, ?, 1, 0, ?, ?)
            """,
            (location, clean_name, service_time, datetime.now().astimezone().isoformat()),
        )


def update_counter(
    counter_id: int,
    queue_length: int,
    service_time: float,
    is_active: bool,
) -> None:
    if queue_length < 0:
        raise ValueError("Queue length cannot be negative.")
    if not 0 < service_time <= 180:
        raise ValueError("Service time must be greater than 0 and no more than 180 minutes.")
    with get_connection() as connection:
        cursor = connection.execute(
            """
            UPDATE service_counters
            SET queue_length = ?, average_service_time = ?, is_active = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                queue_length,
                service_time,
                int(is_active),
                datetime.now().astimezone().isoformat(timespec="seconds"),
                counter_id,
            ),
        )
        if cursor.rowcount == 0:
            raise ValueError("That service counter no longer exists. Refresh and try again.")


def delete_counter(counter_id: int) -> None:
    with get_connection() as connection:
        cursor = connection.execute(
            "DELETE FROM service_counters WHERE id = ?", (counter_id,)
        )
        if cursor.rowcount == 0:
            raise ValueError("That service counter no longer exists. Refresh and try again.")


def get_queue_summary() -> dict:
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT COALESCE(SUM(queue_length), 0) AS queue_length,
                   COALESCE(SUM(is_active), 0) AS active_counters,
                   AVG(CASE WHEN is_active = 1 THEN average_service_time END) AS average_service_time
            FROM service_counters
            """
        ).fetchone()
    return {
        "queue_length": int(row["queue_length"]),
        "active_counters": int(row["active_counters"]),
        "average_service_time": float(row["average_service_time"] or 0),
    }


def add_queue_record(values: dict, predicted_wait: float, source: str = "prediction") -> None:
    now = datetime.now().astimezone()
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO queue_records
            (location_type, queue_length, active_counters, average_service_time,
             day_of_week, time_slot, priority_customers, actual_waiting_time,
             predicted_waiting_time, source, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, NULL, ?, ?, ?)
            """,
            (
                values["location_type"],
                values["queue_length"],
                values["active_counters"],
                values["average_service_time"],
                values["day_of_week"],
                values["time_slot"],
                values["priority_customers"],
                predicted_wait,
                source,
                now.isoformat(timespec="seconds"),
            ),
        )


def get_queue_records(limit: int | None = None) -> pd.DataFrame:
    query = "SELECT * FROM queue_records ORDER BY created_at DESC"
    parameters = ()
    if limit is not None:
        query += " LIMIT ?"
        parameters = (max(1, int(limit)),)
    with get_connection() as connection:
        return pd.read_sql_query(query, connection, params=parameters)
