from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class EloParameters:
    k: float = 20.0
    home_bonus: float = 65.0


def expected_score(rating_a: float, rating_b: float) -> float:
    return 1.0 / (1.0 + 10.0 ** ((rating_b - rating_a) / 400.0))


def build_elo(matches: pd.DataFrame, parameters: EloParameters = EloParameters()) -> pd.DataFrame:
    """Chronologically update Elo; two rows are emitted per match."""
    ratings: dict[int, float] = {}
    team_first_season: dict[int, int] = {}
    output = []
    matches = matches.sort_values(["kickoff_utc", "match_id"]).copy()

    for row in matches.itertuples(index=False):
        if (
            bool(getattr(row, "is_finished", False))
            and pd.notna(getattr(row, "home_goals_ft", None))
            and pd.notna(getattr(row, "away_goals_ft", None))
        ):
            home = int(row.home_team_id)
            away = int(row.away_team_id)
            season = int(row.season_start_year)
            home_before = ratings.get(home)
            away_before = ratings.get(away)
            if home_before is None:
                home_before = ratings.get("league_average", 1500.0)
                ratings[home] = home_before
                team_first_season[home] = season
            if away_before is None:
                away_before = ratings.get("league_average", 1500.0)
                ratings[away] = away_before
                team_first_season[away] = season

            home_expected = expected_score(home_before + parameters.home_bonus, away_before)
            home_goals = float(row.home_goals_ft)
            away_goals = float(row.away_goals_ft)
            if home_goals > away_goals:
                result = 1.0
            elif home_goals == away_goals:
                result = 0.5
            else:
                result = 0.0
            goal_diff = abs(home_goals - away_goals)
            multiplier = 1.0 if goal_diff == 1 else 1.5 if goal_diff == 2 else 1.75 + (goal_diff - 3) * 0.125
            delta = parameters.k * multiplier * (result - home_expected)

            home_after = home_before + delta
            away_after = away_before - delta
            ratings[home] = home_after
            ratings[away] = away_after
            output.extend([
                {
                    "team_id": home,
                    "match_id": int(row.match_id),
                    "rating_before": round(home_before, 3),
                    "rating_after": round(home_after, 3),
                    "k_factor": round(parameters.k * multiplier, 3),
                },
                {
                    "team_id": away,
                    "match_id": int(row.match_id),
                    "rating_before": round(away_before, 3),
                    "rating_after": round(away_after, 3),
                    "k_factor": round(parameters.k * multiplier, 3),
                },
            ])
    return pd.DataFrame(output)


def elo_probabilities(home_rating: float, away_rating: float, home_bonus: float = 65.0):
    """Heuristic Elo-to-three-way probabilities with a draw component."""
    draw = 0.25
    home_win = expected_score(home_rating + home_bonus, away_rating)
    away_win = 1.0 - home_win
    home_win *= 1.0 - draw
    away_win *= 1.0 - draw
    return np.array([home_win, draw, away_win], dtype=float)


def brier_score(actual: np.ndarray, predicted: np.ndarray) -> float:
    """Standard multiclass Brier score: mean sum of squared probability errors."""
    actual_one_hot = np.eye(3)[actual]
    return float(np.mean(np.sum((actual_one_hot - predicted) ** 2, axis=1)))
