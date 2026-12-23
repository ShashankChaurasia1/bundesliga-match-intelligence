from __future__ import annotations

import argparse
import time
from pathlib import Path

import pandas as pd
from sqlalchemy import text

from src.extract.openligadb import extract_raw
from src.load.database import get_engine, init_schema, upsert
from src.modelling.elo import EloParameters, build_elo
from src.quality.checks import run_quality_checks
from src.transform.clean import flatten_matches, flatten_official_tables


def start_run(engine, step: str, mode: str) -> int:
    with engine.begin() as conn:
        result = conn.execute(
            text("""
                INSERT INTO etl_run_log
                (pipeline_step, started_at, status, rows_extracted, rows_loaded, watermark)
                VALUES (:step, CURRENT_TIMESTAMP, 'RUNNING', 0, 0, :mode)
            """),
            {"step": step, "mode": mode},
        )
        if engine.dialect.name == "postgresql":
            return int(result.inserted_primary_key[0])
        return int(conn.execute(text("SELECT last_insert_rowid()")).scalar_one())


def finish_run(engine, run_id: int, status: str, extracted: int = 0, loaded: int = 0, error: str | None = None):
    with engine.begin() as conn:
        conn.execute(
            text("""
                UPDATE etl_run_log
                SET finished_at=CURRENT_TIMESTAMP, status=:status, rows_extracted=:extracted,
                    rows_loaded=:loaded, error_message=:error
                WHERE run_id=:run_id
            """),
            {"status": status, "extracted": extracted, "loaded": loaded, "error": error, "run_id": run_id},
        )


def run_pipeline(mode: str = "full", database_url: str | None = None) -> dict:
    engine = get_engine(database_url)
    init_schema(engine)
    step = "extract_transform_load"
    run_id = start_run(engine, step, mode)

    try:
        saved = extract_raw(mode=mode)
        frames = flatten_matches("data/raw")
        official = flatten_official_tables("data/raw")

        loaded = 0
        loaded += upsert(engine, frames["leagues"], "dim_league", ["league_shortcut"])
        loaded += upsert(engine, frames["teams"], "dim_team", ["team_id"])
        loaded += upsert(engine, frames["venues"], "dim_venue", ["venue_id"])
        loaded += upsert(engine, frames["matches"], "fact_match", ["match_id"])

        goal_ids = frames["goals"]
        if not goal_ids.empty:
            match_ids = goal_ids["match_id"].dropna().astype(int).unique().tolist()
            with engine.begin() as conn:
                for match_id in match_ids:
                    conn.execute(text("DELETE FROM fact_goal WHERE match_id=:match_id"), {"match_id": match_id})
        loaded += upsert(engine, goal_ids, "fact_goal", ["goal_id"])

        if not official.empty:
            matches = pd.read_sql("SELECT * FROM fact_match", engine)
            points_rows = []
            finished_matches = matches[matches["is_finished"].astype(bool)]
            for (league, season), group in finished_matches.groupby(["league_shortcut", "season_start_year"]):
                team_points = {}
                for row in group.itertuples(index=False):
                    home, away = row.home_team_id, row.away_team_id
                    team_points.setdefault(home, 0)
                    team_points.setdefault(away, 0)
                    if row.home_goals_ft > row.away_goals_ft:
                        team_points[home] += 3
                    elif row.home_goals_ft < row.away_goals_ft:
                        team_points[away] += 3
                    else:
                        team_points[home] += 1
                        team_points[away] += 1
                official_group = official[(official["league_shortcut"] == league) & (official["season_start_year"] == season)]
                for team_row in official_group.itertuples(index=False):
                    team_id = int(team_row.team_id)
                    official_points = int(team_row.official_points or 0)
                    computed = int(team_points.get(team_id, 0))
                    points_rows.append({
                        "league_shortcut": league,
                        "season_start_year": int(season),
                        "team_id": team_id,
                        "official_points": official_points,
                        "computed_points": computed,
                        "points_diff": computed - official_points,
                    })
            upsert(engine, pd.DataFrame(points_rows), "table_validation", ["league_shortcut", "season_start_year", "team_id"])

        matches = pd.read_sql("SELECT * FROM fact_match", engine)
        elo = build_elo(matches, EloParameters())
        upsert(engine, elo, "elo_rating", ["team_id", "match_id"])

        checks = run_quality_checks(engine, run_id)
        error_checks = [check for check in checks if check["severity"] == "ERROR" and not check["passed"]]
        if error_checks:
            finish_run(engine, run_id, "FAILED", len(saved), loaded, f"{len(error_checks)} ERROR data-quality checks failed")
            return {"status": "FAILED", "run_id": run_id, "checks": checks}

        finish_run(engine, run_id, "SUCCESS", len(saved), loaded)
        return {"status": "SUCCESS", "run_id": run_id, "checks": checks}
    except Exception as error:
        finish_run(engine, run_id, "FAILED", error=str(error))
        raise


def main():
    parser = argparse.ArgumentParser(description="Run the Bundesliga Match Intelligence pipeline")
    parser.add_argument("--mode", choices=("full", "incremental"), default="full")
    parser.add_argument("--database-url")
    args = parser.parse_args()
    result = run_pipeline(args.mode, args.database_url)
    print(result)


if __name__ == "__main__":
    main()
