import streamlit as st

from app.data import database_available, query

if not database_available():
    st.info("Load the database before using this page.")
else:
    leagues = query("SELECT league_shortcut FROM dim_league ORDER BY league_shortcut")
    league = st.segmented_control("League", leagues["league_shortcut"].tolist(), default="bl1")
    seasons = query(
        "SELECT DISTINCT season_start_year FROM fact_match WHERE league_shortcut=:league ORDER BY season_start_year DESC",
        {"league": league},
    )
    season = st.selectbox("Season", seasons["season_start_year"].tolist())
    matchday = st.slider("As of matchday", 1, 34, 34)

    table = query("""
        WITH team_games AS (
            SELECT home_team_id AS team_id,
                   CASE WHEN home_goals_ft>away_goals_ft THEN 3 WHEN home_goals_ft=away_goals_ft THEN 1 ELSE 0 END AS points,
                   COALESCE(home_goals_ft,0) AS gf, COALESCE(away_goals_ft,0) AS ga
            FROM fact_match
            WHERE league_shortcut=:league AND season_start_year=:season AND matchday<=:matchday AND is_finished
            UNION ALL
            SELECT away_team_id,
                   CASE WHEN away_goals_ft>home_goals_ft THEN 3 WHEN away_goals_ft=home_goals_ft THEN 1 ELSE 0 END,
                   COALESCE(away_goals_ft,0), COALESCE(home_goals_ft,0)
            FROM fact_match
            WHERE league_shortcut=:league AND season_start_year=:season AND matchday<=:matchday AND is_finished
        )
        SELECT t.team_name, SUM(points) AS points,
               SUM(gf)-SUM(ga) AS goal_difference, SUM(gf) AS goals_for
        FROM team_games g JOIN dim_team t ON t.team_id=g.team_id
        GROUP BY t.team_name
        ORDER BY points DESC, goal_difference DESC, goals_for DESC
    """, {"league": league, "season": season, "matchday": matchday})
    st.dataframe(table, hide_index=True, alt="League table rebuilt from match results")
