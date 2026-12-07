import sqlite3

import streamlit as st

from src.config import LOCATIONS
from src.database import add_counter, delete_counter, get_counters, update_counter
from src.ui import apply_styles, initialize_app, page_header

st.set_page_config(page_title="Admin Panel | Queue Time Predictor", page_icon="🛠️", layout="wide")
initialize_app()
apply_styles()
page_header("Counter administration", "Add service points and keep live queue conditions up to date.")
counters = get_counters()
if not counters.empty:
    st.dataframe(
        counters[["location_type", "counter_name", "is_active", "queue_length", "average_service_time", "updated_at"]],
        width="stretch",
        hide_index=True,
        column_config={
            "is_active": st.column_config.CheckboxColumn("Active"),
            "average_service_time": st.column_config.NumberColumn("Service time", format="%.1f min"),
        },
    )

with st.expander("Add a service counter"):
    with st.form("add_counter"):
        location = st.selectbox("Location", LOCATIONS, key="new_location")
        name = st.text_input("Counter name", placeholder="e.g. Admissions 3")
        service_time = st.number_input("Average service time (minutes)", min_value=0.1, max_value=180.0, value=5.0, step=0.5)
        add_clicked = st.form_submit_button("Add counter", type="primary")
    if add_clicked:
        try:
            add_counter(location, name, service_time)
        except (ValueError, sqlite3.IntegrityError) as error:
            st.error(f"Could not add counter: {error}")
        else:
            st.success("Counter added.")
            st.rerun()

if counters.empty:
    st.info("Add a counter to get started.")
else:
    choices = {
        f"{row.counter_name} · {row.location_type}": int(row.id)
        for row in counters.itertuples()
    }
    selected_name = st.selectbox("Select a counter to update", list(choices))
    selected = counters[counters["id"] == choices[selected_name]].iloc[0]
    with st.form("update_counter"):
        queue = st.number_input("Current queue length", min_value=0, max_value=1000, value=int(selected["queue_length"]), step=1)
        service = st.number_input("Average service time (minutes)", min_value=0.1, max_value=180.0, value=float(selected["average_service_time"]), step=0.5)
        active = st.checkbox("Counter is active", value=bool(selected["is_active"]))
        update_clicked = st.form_submit_button("Save counter status", type="primary")
    if update_clicked:
        try:
            update_counter(int(selected["id"]), int(queue), float(service), active)
        except ValueError as error:
            st.error(str(error))
        else:
            st.success("Counter status saved.")
            st.rerun()

    with st.expander("Remove a counter"):
        confirm = st.checkbox(f"Confirm removal of {selected_name}", key="confirm_delete")
        if st.button("Delete selected counter", disabled=not confirm):
            try:
                delete_counter(int(selected["id"]))
            except ValueError as error:
                st.error(str(error))
            else:
                st.success("Counter removed.")
                st.rerun()

st.caption("This demo admin page has no authentication. Add access control before exposing it beyond a trusted local environment.")
