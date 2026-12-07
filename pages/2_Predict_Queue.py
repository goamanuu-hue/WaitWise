from datetime import datetime, timedelta

import streamlit as st

from src.config import DAYS, LOCATIONS, TIME_SLOTS
from src.database import add_queue_record
from src.prediction import congestion_level, predict_wait
from src.ui import apply_styles, initialize_app, page_header

st.set_page_config(page_title="Predict a Wait | Queue Time Predictor", page_icon="⏱️", layout="wide")
initialize_app()
apply_styles()
page_header("Predict your wait", "Enter the current queue conditions for a grounded, explainable estimate.")

with st.form("prediction_form"):
    first, second = st.columns(2)
    with first:
        location = st.selectbox("Service location", LOCATIONS)
        queue_length = st.number_input("People currently waiting", min_value=0, max_value=500, value=8, step=1)
        active_counters = st.number_input("Active service counters", min_value=1, max_value=100, value=2, step=1)
        average_service_time = st.number_input(
            "Average service time per person (minutes)",
            min_value=0.1,
            max_value=180.0,
            value=6.0,
            step=0.5,
        )
    with second:
        day = st.selectbox("Day of the week", DAYS, index=datetime.now().weekday())
        current_hour = datetime.now().hour
        slot_index = 0 if current_hour < 11 else 1 if current_hour < 14 else 2 if current_hour < 17 else 3
        time_slot = st.selectbox("Time of day", TIME_SLOTS, index=slot_index)
        priority_customers = st.number_input(
            "Priority customers already in the queue",
            min_value=0,
            max_value=int(queue_length),
            value=0,
            step=1,
        )
    submitted = st.form_submit_button("Estimate my wait", type="primary", width="stretch")

if submitted:
    values = {
        "location_type": location,
        "queue_length": int(queue_length),
        "active_counters": int(active_counters),
        "average_service_time": float(average_service_time),
        "day_of_week": day,
        "time_slot": time_slot,
        "priority_customers": int(priority_customers),
    }
    try:
        result = predict_wait(values)
        add_queue_record(values, result["waiting_time"])
    except (ValueError, FileNotFoundError) as error:
        st.error(str(error))
    else:
        level = congestion_level(values["queue_length"], values["active_counters"])
        completion = datetime.now().astimezone() + timedelta(
            minutes=result["waiting_time"] + values["average_service_time"]
        )
        left, middle, right = st.columns(3)
        left.metric("Estimated wait", f"{result['waiting_time']:.0f} min")
        middle.metric("Likely range", f"{result['lower_bound']:.0f}–{result['upper_bound']:.0f} min")
        right.metric("Queue congestion", level)
        st.success(f"Estimated service completion: **{completion.strftime('%I:%M %p').lstrip('0')}**")
        st.caption(
            f"Estimated with {result['model_name']}. The interval is an empirical model uncertainty range, "
            "not a guarantee. A prediction record has been saved to your local history."
        )
        suggestions = {
            "Low": "Low congestion — visit now.",
            "Medium": "Medium congestion — expect a moderate wait.",
            "High": "High congestion — consider visiting later.",
        }
        st.info(suggestions[level])
