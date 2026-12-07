import plotly.express as px
import streamlit as st

from src.analytics import load_history
from src.config import LOCATIONS
from src.ui import apply_styles, initialize_app, page_header

st.set_page_config(page_title="Queue Analytics | Queue Time Predictor", page_icon="📊", layout="wide")
initialize_app()
apply_styles()
page_header("Queue analytics", "Explore service patterns, peak periods, and location-level wait trends.")
history = load_history()
if history.empty:
    st.info("There are no queue records to analyze yet.")
    st.stop()

available = sorted(history["location_type"].dropna().unique().tolist())
selected = st.multiselect("Service locations", available, default=available)
data = history[history["location_type"].isin(selected)].dropna(subset=["waiting_time"]).copy()
if data.empty:
    st.warning("No wait-time records match the selected locations.")
    st.stop()

average = data["waiting_time"].mean()
peak_hour = int(data.groupby("hour")["waiting_time"].mean().idxmax())
busy_day = data.groupby("day_of_week")["waiting_time"].mean().idxmax()
col1, col2, col3 = st.columns(3)
col1.metric("Average waiting time", f"{average:.1f} min")
col2.metric("Peak hour", f"{peak_hour:02d}:00")
col3.metric("Busiest day", str(busy_day))

daily = data.groupby(["date", "location_type"], as_index=False)["waiting_time"].mean()
chart1 = px.line(
    daily, x="date", y="waiting_time", color="location_type", markers=True,
    labels={"date": "Date", "waiting_time": "Average wait (min)", "location_type": "Location"},
    color_discrete_sequence=["#8b72ff", "#40a9ff", "#32d6b0", "#ffae6b"],
)
chart1.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
st.subheader("Daily waiting-time trend")
st.plotly_chart(chart1, width="stretch")

left, right = st.columns(2)
with left:
    st.subheader("Average wait by location")
    location_avg = data.groupby("location_type", as_index=False)["waiting_time"].mean()
    chart2 = px.bar(
        location_avg, x="location_type", y="waiting_time", color="location_type",
        labels={"location_type": "Location", "waiting_time": "Average wait (min)"},
        color_discrete_sequence=["#8b72ff", "#40a9ff", "#32d6b0", "#ffae6b"],
    )
    chart2.update_layout(template="plotly_dark", showlegend=False, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(chart2, width="stretch")
with right:
    st.subheader("Busy hours")
    hourly = data.groupby("hour", as_index=False)["waiting_time"].mean()
    chart3 = px.bar(
        hourly, x="hour", y="waiting_time",
        labels={"hour": "Hour of day", "waiting_time": "Average wait (min)"},
        color_discrete_sequence=["#5797ff"],
    )
    chart3.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(chart3, width="stretch")
st.caption("Analytics combine simulated sample observations with predictions saved by users. Simulated records are labelled in History.")
