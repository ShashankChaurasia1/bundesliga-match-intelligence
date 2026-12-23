import pandas as pd

from src.load.database import get_engine, init_schema


def test_hand_calculated_points_and_goal_difference(tmp_path):
    engine = get_engine(f"sqlite:///{tmp_path/'test.db'}")
    init_schema(engine)
    with engine.begin() as conn:
        for league in ("bl1", "bl2"):
            conn.exec_driver_sql(
                "INSERT OR IGNORE INTO dim_league VALUES (?, ?, ?)",
                (league, "League", 1 if league == "bl1" else 2),
            )
        for team_id, name in ((1, "A"), (2, "B"), (3, "C")):
            conn.exec_driver_sql(
                "INSERT OR IGNORE INTO dim_team VALUES (?, ?, '', '')",
                (team_id, name),
            )
        rows = [
            (1, "bl1", 2024, 1, "2024-08-20T18:30:00Z", 1, 2, 2, 1, True),
            (2, "bl1", 2024, 2, "2024-08-27T18:30:00Z", 1, 3, 0, 0, True),
            (3, "bl1", 2024, 2, "2024-08-28T18:30:00Z", 2, 3, 1, 2, True),
        ]
        conn.exec_driver_sql("DELETE FROM fact_match")
        for row in rows:
            conn.exec_driver_sql(
                "INSERT INTO fact_match "
                "(match_id,league_shortcut,season_start_year,matchday,kickoff_utc,"
                "home_team_id,away_team_id,home_goals_ft,away_goals_ft,is_finished) "
                "VALUES (?,?,?,?,?,?,?,?,?,?)",
                row,
            )
    table = pd.read_sql(
        """
        WITH games AS (
            SELECT home_team_id team_id,
                   CASE WHEN home_goals_ft>away_goals_ft THEN 3 WHEN home_goals_ft=away_goals_ft THEN 1 ELSE 0 END points,
                   home_goals_ft gf, away_goals_ft ga
            FROM fact_match WHERE is_finished
            UNION ALL
            SELECT away_team_id,
                   CASE WHEN away_goals_ft>home_goals_ft THEN 3 WHEN away_goals_ft=home_goals_ft THEN 1 ELSE 0 END,
                   away_goals_ft, home_goals_ft
            FROM fact_match WHERE is_finished
        )
        SELECT team_id,SUM(points) points,SUM(gf)-SUM(ga) gd
        FROM games GROUP BY team_id ORDER BY points DESC
        """,
        engine,
    )
    assert table.loc[table.team_id == 1, "points"].iloc[0] == 4
    assert table.loc[table.team_id == 1, "gd"].iloc[0] == 1
