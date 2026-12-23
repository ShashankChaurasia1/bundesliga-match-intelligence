import streamlit as st

from app.data import database_available, query

if not database_available():
    st.info("Load the database before using this page.")
else:
    rates = query("""
        SELECT league_shortcut, season_start_year,
               AVG(CASE WHEN home_goals_ft>away_goals_ft THEN 1.0 ELSE 0.0 END) AS home_win_rate
        FROM fact_match
        WHERE is_finished
        GROUP BY league_shortcut, season_start_year
        ORDER BY season_start_year
    """)
    league = st.segmented_control("League", ["bl1", "bl2"], default="bl1")
    selected = rates[rates["league_shortcut"] == league]
    st.line_chart(selected, x="season_start_year", y="home_win_rate", alt="Home win rate by season for the selected Bundesliga league")
