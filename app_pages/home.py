import streamlit as st

from app.data import database_available, query

if not database_available():
    st.error(
        "The database is unavailable or has not been initialized. Configure "
        "DATABASE_URL in Streamlit secrets, then load the schema and data.",
        title="Database setup required",
    )
    st.code("python -m src.pipeline --mode full")
else:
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
