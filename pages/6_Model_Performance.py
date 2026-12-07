import pandas as pd
import streamlit as st

from src.prediction import load_model_bundle
from src.ui import apply_styles, initialize_app, page_header

st.set_page_config(page_title="Model Performance | Queue Time Predictor", page_icon="🧠", layout="wide")
initialize_app()
apply_styles()
page_header("Model performance", "Transparent held-out evaluation of the candidate regression models.")
bundle = load_model_bundle()
metrics = pd.DataFrame(bundle["metrics"]).T.rename(
    columns={"mae": "MAE (min)", "mse": "MSE (min²)", "rmse": "RMSE (min)", "r2": "R²"}
)
metrics.index.name = "Algorithm"
metrics = metrics.reset_index()
metrics["Selected"] = metrics["Algorithm"].eq(bundle["model_name"])
st.dataframe(
    metrics.style.format({"MAE (min)": "{:.2f}", "MSE (min²)": "{:.2f}", "RMSE (min)": "{:.2f}", "R²": "{:.3f}"}),
    width="stretch",
    hide_index=True,
)
left, right = st.columns(2)
left.metric("Selected model", bundle["model_name"])
right.metric("Validation uncertainty (90th percentile absolute error)", f"±{bundle['uncertainty_minutes']:.1f} min")
st.caption(
    f"Evaluation uses a reproducible 80/20 train/validation split (random state 42), "
    f"{bundle['training_rows']:,} usable rows, and MAE selection. "
    f"Validation set: {bundle['validation_rows']:,} records. Model trained: {bundle['trained_at']}."
)
st.warning(
    "The bundled dataset is simulated, not measured from a real queue. Metrics describe performance on "
    "held-out simulated records and should not be treated as real-world accuracy."
)
