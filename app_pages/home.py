import pandas as pd
import streamlit as st

from app.data import database_available, query

if not database_available():
    st.error("Database is not loaded yet.", title="Run the pipeline")
    st.code("python -m src.pipeline --mode full")
else:
    summary = query("""
        SELECT COUNT(*) AS matches,
               COUNT(DISTINCT team_id) AS teams
        FROM fact_match CROSS JOIN (
            SELECT team_id FROM dim_team
        ) teams
    """)
    matches = query("SELECT COUNT(*) AS value FROM fact_match").iloc[0]["value"]
    seasons = query("SELECT COUNT(DISTINCT season_start_year) AS value FROM fact_match").iloc[0]["value"]
    elo = query("SELECT COUNT(*) AS value FROM elo_rating").iloc[0]["value"]

    with st.container(horizontal=True):
        st.metric("Matches", f"{int(matches):,}", border=True)
        st.metric("Seasons", int(seasons), border=True)
        st.metric("Elo observations", f"{int(elo):,}", border=True)
        st.metric("Teams", int(query("SELECT COUNT(*) AS value FROM dim_team").iloc[0]["value"]), border=True)

    st.subheader("Goals per season")
    goals = query("""
        SELECT season_start_year,
               AVG(COALESCE(home_goals_ft,0)+COALESCE(away_goals_ft,0)) AS goals_per_match
        FROM fact_match
        WHERE is_finished
        GROUP BY season_start_year
        ORDER BY season_start_year
    """)
    st.line_chart(goals, x="season_start_year", y="goals_per_match", alt="Goals per match rising and falling across seasons")
