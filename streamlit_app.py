import streamlit as st
import pandas as pd
import os

st.set_page_config(page_title="Neuro-Cursor | AI Virtual Mouse", page_icon="🖱️", layout="wide")

st.title("🖱️ NEURO-CURSOR — AI Virtual Mouse Analytics")
st.caption("Live gesture telemetry & history dashboard for the Python + OpenCV + MediaPipe Virtual Mouse.")

HISTORY_FILE = "virtual_mouse_history.csv"

uploaded = st.sidebar.file_uploader("Upload your virtual_mouse_history.csv", type=["csv"])
if uploaded:
    df = pd.read_csv(uploaded)
elif os.path.exists(HISTORY_FILE):
    df = pd.read_csv(HISTORY_FILE)
else:
    df = pd.DataFrame(columns=["Timestamp", "Action", "Mode", "Details"])

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Actions", len(df))
c2.metric("Left Clicks", (df["Action"] == "Left Click").sum() if not df.empty else 0)
c3.metric("Right Clicks", (df["Action"] == "Right Click").sum() if not df.empty else 0)
c4.metric("Screenshots", (df["Action"] == "Screenshot").sum() if not df.empty else 0)

if not df.empty:
    st.subheader("Actions Breakdown")
    st.bar_chart(df["Action"].value_counts())
    st.subheader("Full Activity History")
    st.dataframe(df.iloc[::-1], use_container_width=True)
else:
    st.info("No history data yet. Run `virtual_mouse_dashboard.py` locally or upload your `virtual_mouse_history.csv` in the sidebar.")