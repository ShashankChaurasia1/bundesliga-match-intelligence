import streamlit as st

from app.data import database_available, query

if not database_available():
    st.info("Load the database before using this page.")
else:
    teams = query("SELECT team_id, team_name FROM dim_team ORDER BY team_name")
    team_name = st.selectbox("Team", teams["team_name"].tolist())
    team_id = int(teams.loc[teams.team_name == team_name, "team_id"].iloc[0])
    history = query("""
        SELECT m.kickoff_utc AS date, e.rating_after AS elo
        FROM elo_rating e JOIN fact_match m ON m.match_id=e.match_id
        WHERE e.team_id=:team_id
        ORDER BY m.kickoff_utc
    """, {"team_id": team_id})
    if history.empty:
        st.warning("No Elo observations are available for this team.")
    else:
        st.line_chart(history, x="date", y="elo", alt=f"Elo rating history for {team_name}")
