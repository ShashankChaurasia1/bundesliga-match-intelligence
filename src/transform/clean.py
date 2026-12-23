from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


def parse_utc(value: str | None):
    return pd.to_datetime(value, utc=True) if value else None


def flatten_matches(raw_dir: Path | str, leagues=("bl1", "bl2"), seasons=range(2010, 2026)):
    leagues_df = pd.DataFrame([
        {"league_shortcut": "bl1", "league_name": "1. Bundesliga", "tier": 1},
        {"league_shortcut": "bl2", "league_name": "2. Bundesliga", "tier": 2},
    ])
    team_rows: dict[int, dict] = {}
    venue_rows: dict[int, dict] = {}
    match_rows: list[dict] = []
    goal_rows: list[dict] = []
    raw_dir = Path(raw_dir)

    for league in leagues:
        for season in seasons:
            path = raw_dir / f"{league}_{season}.json"
            if not path.exists():
                continue
            matches = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(matches, list):
                continue
            for match in matches:
                team1 = match.get("team1") or {}
                team2 = match.get("team2") or {}
                for team in (team1, team2):
                    team_id = team.get("teamId")
                    if team_id is not None:
                        team_rows[team_id] = {
                            "team_id": team_id,
                            "team_name": team.get("teamName"),
                            "short_name": team.get("shortName"),
                            "icon_url": team.get("teamIconUrl"),
                        }
                location = match.get("location") or {}
                venue_id = location.get("locationID")
                if venue_id is not None:
                    venue_rows[venue_id] = {
                        "venue_id": venue_id,
                        "city": location.get("locationCity"),
                        "stadium": location.get("locationStadium"),
                    }
                results = match.get("matchResults") or []
                final_names = {"endresult", "end ergebnis", "endergebnis"}
                halftime_names = {"halftime", "halftime result", "halbzeitergebnis", "halbzeit"}
                final = next((
                    r for r in results
                    if r.get("resultTypeID") == 2
                    or str(r.get("resultName", "")).strip().lower() in final_names
                ), None)
                halftime = next((
                    r for r in results
                    if r.get("resultTypeID") == 1
                    or str(r.get("resultName", "")).strip().lower() in halftime_names
                ), None)
                match_id = match.get("matchID")
                match_rows.append({
                    "match_id": match_id,
                    "league_shortcut": league,
                    "season_start_year": season,
                    "matchday": (match.get("group") or {}).get("groupOrderID"),
                    "kickoff_utc": parse_utc(match.get("matchDateTimeUTC")),
                    "home_team_id": team1.get("teamId"),
                    "away_team_id": team2.get("teamId"),
                    "home_goals_ht": halftime.get("pointsTeam1") if halftime else None,
                    "away_goals_ht": halftime.get("pointsTeam2") if halftime else None,
                    "home_goals_ft": final.get("pointsTeam1") if final else None,
                    "away_goals_ft": final.get("pointsTeam2") if final else None,
                    "is_finished": bool(match.get("matchIsFinished")),
                    "attendance": match.get("numberOfViewers"),
                    "venue_id": venue_id,
                    "last_update_utc": parse_utc(match.get("lastUpdateDateTime")),
                })
                for goal in match.get("goals") or []:
                    goal_id = goal.get("goalID")
                    if goal_id is None:
                        continue
                    goal_rows.append({
                        "goal_id": goal_id,
                        "match_id": match_id,
                        "minute": goal.get("matchMinute"),
                        "scorer_id": goal.get("goalGetterID"),
                        "scorer_name": goal.get("goalGetterName"),
                        "score_home_after": goal.get("scoreTeam1") if goal.get("scoreTeam1") is not None else 0,
                        "score_away_after": goal.get("scoreTeam2") if goal.get("scoreTeam2") is not None else 0,
                        "is_penalty": bool(goal.get("isPenalty")),
                        "is_own_goal": bool(goal.get("isOwnGoal")),
                        "is_overtime": bool(goal.get("isOvertime")),
                    })
    return {
        "leagues": leagues_df,
        "teams": pd.DataFrame(team_rows.values()),
        "venues": pd.DataFrame(venue_rows.values()),
        "matches": pd.DataFrame(match_rows),
        "goals": pd.DataFrame(goal_rows),
    }


def flatten_official_tables(raw_dir: Path | str, leagues=("bl1", "bl2"), seasons=range(2010, 2026)):
    rows = []
    raw_dir = Path(raw_dir)
    for league in leagues:
        for season in seasons:
            path = raw_dir / f"{league}_{season}_table.json"
            if not path.exists():
                continue
            table = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(table, dict):
                table = table.get("table") or table.get("teams") or []
            for team in table or []:
                team_id = team.get("teamInfoId") or team.get("teamId")
                if team_id is not None:
                    rows.append({
                        "league_shortcut": league,
                        "season_start_year": season,
                        "team_id": team_id,
                        "official_points": team.get("points"),
                    })
    return pd.DataFrame(rows)
