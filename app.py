"""
app.py
------
Interactive Streamlit dashboard for the log monitoring tool.

Run locally:   streamlit run app.py
Deploy free:   push to GitHub, then share.streamlit.io -> point at this file.
"""

import os
import pandas as pd
import plotly.express as px
import streamlit as st

import database
import pipeline

st.set_page_config(page_title="Log Monitoring & Incident Analytics",
                   page_icon="📊", layout="wide")

# Build the database on first run (handy for cloud deployment where logs.db
# is not committed to the repo).
if not os.path.exists(database.DB_PATH):
    with st.spinner("Setting up sample data for the first time..."):
        pipeline.run()


@st.cache_data
def load_all():
    conn = database.get_connection()
    data = {
        "metrics": database.overview_metrics(conn),
        "severity": database.severity_breakdown(conn),
        "by_service": database.errors_by_service(conn),
        "by_team": database.errors_by_team(conn),
        "signatures": database.top_error_signatures(conn),
        "trend": database.hourly_trend(conn),
        "peaks": database.peak_failure_windows(conn),
    }
    conn.close()
    return data


data = load_all()

st.title("📊 Log Monitoring & Incident Analytics")
st.caption("Parses application logs, stores them in SQL, and surfaces error "
           "trends, recurring root causes and peak failure windows.")

# ---- KPI cards ----
m = data["metrics"]
c1, c2, c3, c4 = st.columns(4)
c1.metric("Total events", f"{m['total_events']:,}")
c2.metric("Errors / Critical", f"{m['total_errors']:,}")
c3.metric("Error rate", f"{m['error_rate']}%")
c4.metric("Services monitored", m["services"])

st.divider()

# ---- Row 1: severity + errors by service ----
left, right = st.columns(2)
with left:
    st.subheader("Events by severity")
    fig = px.pie(data["severity"], names="level", values="event_count", hole=0.45)
    st.plotly_chart(fig, width='stretch')
with right:
    st.subheader("Errors by service")
    fig = px.bar(data["by_service"], x="service", y="error_count",
                 color="error_count", color_continuous_scale="Reds")
    st.plotly_chart(fig, width='stretch')

# ---- Row 2: hourly trend ----
st.subheader("Hourly event volume")
trend = data["trend"].copy()
trend["hour_bucket"] = pd.to_datetime(trend["hour_bucket"])
fig = px.line(trend, x="hour_bucket", y=["total_events", "error_events"],
              labels={"value": "events", "hour_bucket": "time", "variable": ""})
st.plotly_chart(fig, width='stretch')

# ---- Row 3: recurring errors + peak windows ----
left, right = st.columns(2)
with left:
    st.subheader("Top recurring errors")
    st.dataframe(data["signatures"], width='stretch', hide_index=True)
with right:
    st.subheader("Peak failure windows")
    st.dataframe(data["peaks"], width='stretch', hide_index=True)

# ---- Row 4: errors by team (JOIN) ----
st.subheader("Errors by owning team")
fig = px.bar(data["by_team"], x="team", y="error_count", color="criticality",
             barmode="group")
st.plotly_chart(fig, width='stretch')

st.caption("Built with Python (pandas, regex), SQL and Streamlit.")
