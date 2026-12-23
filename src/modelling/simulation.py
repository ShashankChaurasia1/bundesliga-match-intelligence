from __future__ import annotations

import numpy as np
import pandas as pd


def simulate_season(
    fixtures: pd.DataFrame,
    elo_by_team: dict[int, float],
    n_sims: int = 10_000,
    starting_points: pd.DataFrame | None = None,
    seed: int = 42,
) -> pd.DataFrame:
    """Vectorized Poisson simulation of remaining Bundesliga fixtures."""
    rng = np.random.default_rng(seed)
    team_ids = sorted(set(fixtures.home_team_id.unique()) | set(fixtures.away_team_id.unique()))
    team_index = {team_id: i for i, team_id in enumerate(team_ids)}
    points = np.zeros((n_sims, len(team_ids)), dtype=np.int16)
    goals_for = np.zeros((n_sims, len(team_ids)), dtype=np.int16)
    goals_against = np.zeros((n_sims, len(team_ids)), dtype=np.int16)

    if starting_points is not None and not starting_points.empty:
        for row in starting_points.itertuples(index=False):
            if row.team_id in team_index:
                points[:, team_index[row.team_id]] = int(row.points)

    if fixtures.empty:
        return pd.DataFrame()

    for row in fixtures.itertuples(index=False):
        home = team_index[row.home_team_id]
        away = team_index[row.away_team_id]
        home_rating = elo_by_team.get(row.home_team_id, 1500.0)
        away_rating = elo_by_team.get(row.away_team_id, 1500.0)
        rating_diff = (home_rating + 65.0 - away_rating) / 400.0
        home_mean = max(0.2, 1.35 * (10 ** rating_diff))
        away_mean = max(0.2, 1.25 * (10 ** -rating_diff))
        home_goals = rng.poisson(home_mean, n_sims)
        away_goals = rng.poisson(away_mean, n_sims)
        goals_for[:, home] += home_goals
        goals_for[:, away] += away_goals
        goals_against[:, home] += away_goals
        goals_against[:, away] += home_goals

        home_wins = home_goals > away_goals
        away_wins = away_goals > home_goals
        draws = home_goals == away_goals
        points[:, home] += home_wins * 3 + draws
        points[:, away] += away_wins * 3 + draws

    goal_diff = goals_for - goals_against
    ranks = np.empty_like(points)
    for simulation in range(n_sims):
        order = sorted(range(len(team_ids)), key=lambda i: (-points[simulation, i], -goal_diff[simulation, i], -goals_for[simulation, i]))
        for rank, team_index_value in enumerate(order, start=1):
            ranks[simulation, team_index_value] = rank

    rows = []
    for team_index_value, team_id in enumerate(team_ids):
        team_ranks = ranks[:, team_index_value]
        rows.append({
            "team_id": team_id,
            "expected_points": round(float(points[:, team_index_value].mean()), 1),
            "p_title": round(float(np.mean(team_ranks == 1)), 4),
            "p_top4": round(float(np.mean(team_ranks <= 4)), 4),
            "p_relegation": round(float(np.mean(team_ranks > len(team_ids) - 3)), 4),
            "n_sims": n_sims,
        })
    return pd.DataFrame(rows)
