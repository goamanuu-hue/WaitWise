import streamlit as st

from src.analytics import load_history
from src.config import LOCATIONS
from src.ui import apply_styles, initialize_app, page_header

st.set_page_config(page_title="History | Queue Time Predictor", page_icon="🗂️", layout="wide")
initialize_app()
apply_styles()
page_header("Historical records", "Review queue observations and prediction activity saved in the local SQLite database.")
history = load_history()
if history.empty:
    st.info("No records are available yet.")
    st.stop()

available_locations = sorted(history["location_type"].dropna().unique().tolist())
left, right = st.columns([1, 1])
with left:
    locations = st.multiselect("Filter by location", available_locations, default=available_locations)
with right:
    sources = st.multiselect("Record type", sorted(history["source"].dropna().unique()), default=sorted(history["source"].dropna().unique()))
filtered = history[history["location_type"].isin(locations) & history["source"].isin(sources)]
st.caption(f"{len(filtered):,} records shown. The starter dataset is simulated; new predictions are saved as they are made.")
display_columns = [
    "created_at", "location_type", "queue_length", "active_counters",
    "average_service_time", "day_of_week", "time_slot", "priority_customers",
    "actual_waiting_time", "predicted_waiting_time", "source",
]
st.dataframe(
    filtered[display_columns].sort_values("created_at", ascending=False),
    width="stretch",
    hide_index=True,
    column_config={
        "created_at": st.column_config.DatetimeColumn("Recorded at", format="YYYY-MM-DD HH:mm"),
        "actual_waiting_time": st.column_config.NumberColumn("Observed wait", format="%.1f min"),
        "predicted_waiting_time": st.column_config.NumberColumn("Predicted wait", format="%.1f min"),
    },
)
csv = filtered[display_columns].to_csv(index=False).encode("utf-8")
st.download_button("Download filtered records (CSV)", data=csv, file_name="queue_history.csv", mime="text/csv")
