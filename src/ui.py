"""Shared visual styling and first-run initialization for Streamlit pages."""

import streamlit as st

from src.config import MODEL_PATH
from src.database import initialize_database
from src.train_model import train_and_compare


def initialize_app() -> None:
    initialize_database()
    if not MODEL_PATH.exists():
        train_and_compare()


def apply_styles() -> None:
    st.markdown(
        """
        <style>
        :root { color-scheme: dark; }
        .stApp { background: #080d1b; color: #eef2ff; }
        [data-testid="stSidebar"] { background: #0e1528; border-right: 1px solid #202b45; }
        [data-testid="stSidebar"] * { color: #dce5ff; }
        [data-testid="stHeader"] { background: rgba(8,13,27,.88); }
        h1, h2, h3 { letter-spacing: -.035em; }
        h1 { color: #f5f7ff; font-weight: 750; }
        .eyebrow { color: #9c8cff; text-transform: uppercase; letter-spacing: .16em;
                   font-size: .73rem; font-weight: 700; margin-bottom: .35rem; }
        .hero { border: 1px solid #273353; border-radius: 22px; padding: 1.65rem 1.8rem;
                background: radial-gradient(ellipse at 92% 10%, #33256d 0, transparent 40%),
                            linear-gradient(125deg,#131d38,#10172b 72%); margin-bottom: 1.1rem; }
        .hero p { color: #b7c3df; max-width: 760px; margin-bottom: .1rem; }
        [data-testid="stMetric"] { background: linear-gradient(145deg,#141e36,#10172a);
            border: 1px solid #263454; padding: 1rem 1.1rem; border-radius: 16px; }
        [data-testid="stMetricLabel"] { color: #aab8d5; }
        [data-testid="stMetricValue"] { color: #f7f8ff; }
        div.stButton > button[kind="primary"] { background: linear-gradient(95deg,#7657f6,#357be8);
            border: 0; color: white; font-weight: 650; }
        div.stButton > button { border-radius: 10px; }
        div[data-testid="stForm"] { background: #10182b; border: 1px solid #253251;
            border-radius: 16px; padding: 1.2rem; }
        [data-testid="stDataFrame"] { border: 1px solid #263454; border-radius: 12px; }
        .stCaption { color: #95a4c2; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def page_header(title: str, description: str, eyebrow: str = "QUEUE TIME PREDICTOR") -> None:
    st.markdown(
        f'<div class="eyebrow">{eyebrow}</div><h1>{title}</h1><p>{description}</p>',
        unsafe_allow_html=True,
    )
