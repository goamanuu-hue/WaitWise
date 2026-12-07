from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
MODEL_DIR = PROJECT_ROOT / "models"
DATABASE_DIR = PROJECT_ROOT / "database"
DATASET_PATH = DATA_DIR / "queue_dataset.csv"
MODEL_PATH = MODEL_DIR / "best_model.pkl"
DATABASE_PATH = DATABASE_DIR / "queue.db"

LOCATIONS = ["College Office", "Canteen", "Hospital", "Bank"]
DAYS = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]
TIME_SLOTS = ["Morning", "Midday", "Afternoon", "Evening"]
FEATURE_COLUMNS = [
    "location_type",
    "queue_length",
    "active_counters",
    "average_service_time",
    "day_of_week",
    "time_slot",
    "priority_customers",
]
CATEGORICAL_FEATURES = ["location_type", "day_of_week", "time_slot"]
NUMERIC_FEATURES = [
    "queue_length",
    "active_counters",
    "average_service_time",
    "priority_customers",
]
TARGET_COLUMN = "actual_waiting_time"
