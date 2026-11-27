import streamlit as st

from projectpilot.seed import ensure_database

ensure_database()  # build the database on a fresh server (does nothing if it already has data)

st.set_page_config(page_title="ProjectPilot AI", page_icon="🛠️", layout="wide")

st.title("ProjectPilot AI")
st.caption("Your intelligent project and document control assistant")

col1, col2, col3 = st.columns(3)
col1.metric("Documents pending approval", 8)
col2.metric("Overdue documents", 3)
col3.metric("Open tasks", 12)