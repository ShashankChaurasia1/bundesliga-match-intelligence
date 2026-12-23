import streamlit as st

from app.data import database_available, query
from src.modelling.elo import elo_probabilities

if not database_available():
    st.info("Load the database before using this page.")
else:
    teams = query("""
        SELECT t.team_id, t.team_name
        FROM dim_team t
        JOIN elo_rating e ON e.team_id=t.team_id
        GROUP BY t.team_id,t.team_name
        ORDER BY t.team_name
    """)
    team_names = teams["team_name"].tolist()
    home_name = st.selectbox("Home team", team_names, index=0)
    away_name = st.selectbox("Away team", team_names, index=min(1, len(team_names)-1))
    home_id = int(teams.loc[teams.team_name == home_name, "team_id"].iloc[0])
    away_id = int(teams.loc[teams.team_name == away_name, "team_id"].iloc[0])

    def latest(team_id):
        row = query("""
            SELECT rating_after FROM elo_rating
            WHERE team_id=:team_id
            ORDER BY match_id DESC LIMIT 1
        """, {"team_id": team_id})
        return float(row.iloc[0]["rating_after"]) if not row.empty else 1500.0

    home_rating, away_rating = latest(home_id), latest(away_id)
    probabilities = elo_probabilities(home_rating, away_rating)
    with st.container(horizontal=True):
        st.metric("Home win", f"{probabilities[0]:.1%}", border=True)
        st.metric("Draw", f"{probabilities[1]:.1%}", border=True)
        st.metric("Away win", f"{probabilities[2]:.1%}", border=True)
