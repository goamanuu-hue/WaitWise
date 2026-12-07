import streamlit as st

from src.analytics import load_history
from src.config import LOCATIONS
from src.database import get_queue_summary
from src.prediction import congestion_level, load_model_bundle
from src.ui import apply_styles, initialize_app, page_header

st.set_page_config(
    page_title="Queue Time Predictor",
    page_icon="⏱️",
    layout="wide",
    initial_sidebar_state="expanded",
)
initialize_app()
apply_styles()
bundle = load_model_bundle()
summary = get_queue_summary()
history = load_history()

st.markdown(
    """
    <div class="hero">
      <div class="eyebrow">LIVE QUEUE INTELLIGENCE</div>
      <h1>Make every minute count.</h1>
      <p>Understand the line before you join it. Explore live service capacity,
      get a machine-learning wait estimate, and plan a calmer time to visit.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

average_wait = (
    float(history["waiting_time"].dropna().mean())
    if not history.empty and history["waiting_time"].notna().any()
    else 0.0
)
status = congestion_level(summary["queue_length"], summary["active_counters"])
metrics = st.columns(4)
metrics[0].metric("People in queues", f"{summary['queue_length']:,}")
metrics[1].metric("Active counters", f"{summary['active_counters']:,}")
metrics[2].metric("Avg. service time", f"{summary['average_service_time']:.1f} min")
metrics[3].metric("Queue status", status)

left, right = st.columns([1.45, 1])
with left:
    page_header("Service overview", "Live counter status across your service locations.")
    if not history.empty:
        import plotly.express as px

        daily = (
            history.dropna(subset=["waiting_time"])
            .groupby(["date", "location_type"], as_index=False)
            .agg(wait=("waiting_time", "mean"))
            .sort_values("date")
            .tail(140)
        )
        chart = px.line(
            daily,
            x="date",
            y="wait",
            color="location_type",
            markers=True,
            labels={"date": "Date", "wait": "Average wait (min)", "location_type": "Location"},
            color_discrete_sequence=["#8b72ff", "#40a9ff", "#32d6b0", "#ffae6b"],
        )
        chart.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            legend_title_text="",
            margin=dict(l=12, r=12, t=18, b=12),
        )
        st.plotly_chart(chart, width="stretch")
    else:
        st.info("Queue analytics will appear once records are available.")

with right:
    page_header("A smarter visit", "Quick guidance from the latest queue signals.")
    recommendation = {
        "Low": "It's looking quiet. Visit now for a shorter wait.",
        "Medium": "Expect a moderate wait. Allow a little extra time.",
        "High": "Queues are busy. Consider visiting at a quieter time.",
    }[status]
    st.info(recommendation)
    if len(LOCATIONS) > 0:
        location = st.selectbox("Find a quieter time", LOCATIONS, key="home_location")
        from src.analytics import best_historical_slot

        slot = best_historical_slot(location)
        if slot:
            st.success(
                f"Historically quieter: **{slot['day_of_week']} {slot['time_slot']}** "
                f"(about {slot['average_wait']:.0f} min; {slot['records']} records)."
            )
        else:
            st.caption("More visit history is needed to recommend a reliable time.")
    st.caption(
        f"Current estimate uses the {bundle['model_name']} trained on "
        f"{bundle['training_rows']:,} simulated sample records."
    )

st.divider()
st.markdown("Use the sidebar to **predict a wait**, explore queue analytics, review history, or manage service counters.")
