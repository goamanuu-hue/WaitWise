"""Train, compare, and persist queue-wait regression models."""

from __future__ import annotations

from datetime import datetime, timezone

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.config import (
    CATEGORICAL_FEATURES,
    FEATURE_COLUMNS,
    MODEL_DIR,
    MODEL_PATH,
    NUMERIC_FEATURES,
    TARGET_COLUMN,
)
from src.data_preprocessing import load_dataset


def _build_preprocessor() -> ColumnTransformer:
    numeric = Pipeline(
        [("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())]
    )
    categorical = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore")),
        ]
    )
    return ColumnTransformer(
        [
            ("numeric", numeric, NUMERIC_FEATURES),
            ("categorical", categorical, CATEGORICAL_FEATURES),
        ]
    )


def train_and_compare(data: pd.DataFrame | None = None) -> dict:
    """Evaluate models on the same held-out split and save the lowest-MAE model."""
    data = load_dataset() if data is None else data.copy()
    usable = data[FEATURE_COLUMNS + [TARGET_COLUMN]].copy()
    usable[TARGET_COLUMN] = pd.to_numeric(usable[TARGET_COLUMN], errors="coerce")
    usable = usable.dropna(subset=[TARGET_COLUMN])
    if len(usable) < 30:
        raise ValueError("At least 30 complete queue records are required for training.")

    x_train, x_test, y_train, y_test = train_test_split(
        usable[FEATURE_COLUMNS],
        usable[TARGET_COLUMN],
        test_size=0.2,
        random_state=42,
    )
    candidates = {
        "Linear Regression": LinearRegression(),
        "Random Forest": RandomForestRegressor(
            n_estimators=180, min_samples_leaf=2, random_state=42, n_jobs=-1
        ),
    }
    results = {}
    fitted_models = {}
    for name, estimator in candidates.items():
        pipeline = Pipeline(
            [("preprocessor", _build_preprocessor()), ("model", estimator)]
        )
        pipeline.fit(x_train, y_train)
        predictions = np.maximum(0, pipeline.predict(x_test))
        results[name] = {
            "mae": float(mean_absolute_error(y_test, predictions)),
            "mse": float(mean_squared_error(y_test, predictions)),
            "rmse": float(np.sqrt(mean_squared_error(y_test, predictions))),
            "r2": float(r2_score(y_test, predictions)),
        }
        fitted_models[name] = pipeline

    best_name = min(results, key=lambda name: results[name]["mae"])
    residuals = np.asarray(y_test) - np.maximum(
        0, fitted_models[best_name].predict(x_test)
    )
    uncertainty = float(np.quantile(np.abs(residuals), 0.9))
    bundle = {
        "model": fitted_models[best_name],
        "model_name": best_name,
        "metrics": results,
        "uncertainty_minutes": uncertainty,
        "feature_columns": FEATURE_COLUMNS,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "training_rows": int(len(usable)),
        "validation_rows": int(len(y_test)),
        "target": TARGET_COLUMN,
        "data_label": "simulated dataset",
    }
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, MODEL_PATH)
    return bundle


if __name__ == "__main__":
    result = train_and_compare()
    print(f"Best model: {result['model_name']}")
    print(pd.DataFrame(result["metrics"]).T.round(3).to_string())
    print(f"Saved trained model to {MODEL_PATH}")
