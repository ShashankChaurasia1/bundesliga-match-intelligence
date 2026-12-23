from __future__ import annotations

import pandas as pd
from sqlalchemy import text


def run_quality_checks(engine, run_id: int | None = None) -> list[dict]:
    checks: list[dict] = []

    def add(rule_name: str, table_name: str, severity: str, failed_rows: int):
        checks.append({
            "rule_name": rule_name,
            "table_name": table_name,
            "severity": severity,
            "passed": failed_rows == 0,
            "failed_rows": failed_rows,
        })

    matches = pd.read_sql("SELECT * FROM fact_match", engine)
    goals = pd.read_sql("SELECT * FROM fact_goal", engine)
    elo = pd.read_sql("SELECT * FROM elo_rating", engine)

    add("Every match has a unique match_id", "fact_match", "ERROR", int(matches["match_id"].duplicated().sum()))
    add("Home team differs from away team", "fact_match", "ERROR", int((matches["home_team_id"] == matches["away_team_id"]).sum()))
    add("No negative full-time scores", "fact_match", "ERROR", int(((matches["home_goals_ft"].fillna(0) < 0) | (matches["away_goals_ft"].fillna(0) < 0)).sum()))
    add("Matchdays are between 1 and 34", "fact_match", "ERROR", int(((matches["matchday"] < 1) | (matches["matchday"] > 34)).sum()))
    add("Kickoff values are present", "fact_match", "ERROR", int(matches["kickoff_utc"].isna().sum()))
    add("Finished matches have final scores", "fact_match", "ERROR", int((matches["is_finished"].astype(bool) & (matches["home_goals_ft"].isna() | matches["away_goals_ft"].isna())).sum()))
    add("All goal match IDs exist", "fact_goal", "ERROR", int((~goals["match_id"].isin(matches["match_id"])).sum()) if not goals.empty else 0)
    add("All goals have valid score totals", "fact_goal", "WARN", int(((goals["score_home_after"].isna()) | (goals["score_away_after"].isna())).sum()) if not goals.empty else 0)
    add("Elo ratings are never null", "elo_rating", "ERROR", int(elo.isna().any(axis=None)) if not elo.empty else 0)
    add("Elo ratings stay between 1000 and 2200", "elo_rating", "ERROR", int(((elo["rating_before"].astype(float) < 1000) | (elo["rating_after"].astype(float) > 2200)).sum()) if not elo.empty else 0)
    add("A complete bl1 season has 306 matches", "fact_match", "WARN", int(sum(
        len(matches[(matches["league_shortcut"] == "bl1") & (matches["season_start_year"] == season) & (matches["is_finished"].astype(bool))]) not in (0, 306)
        for season in range(2010, 2026)
    )))
    add("A complete bl2 season has 306 matches", "fact_match", "WARN", int(sum(
        len(matches[(matches["league_shortcut"] == "bl2") & (matches["season_start_year"] == season) & (matches["is_finished"].astype(bool))]) not in (0, 306)
        for season in range(2010, 2026)
    )))
    add("No duplicate goal IDs", "fact_goal", "ERROR", int(goals["goal_id"].duplicated().sum()) if not goals.empty else 0)

    if run_id is not None:
        with engine.begin() as conn:
            for check in checks:
                conn.execute(
                    text("""
                        INSERT INTO dq_results
                        (run_id, rule_name, table_name, severity, passed, failed_rows)
                        VALUES (:run_id, :rule_name, :table_name, :severity, :passed, :failed_rows)
                    """),
                    {**check, "run_id": run_id},
                )
    return checks
