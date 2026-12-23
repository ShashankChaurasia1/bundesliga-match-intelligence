import numpy as np
import pandas as pd

from src.modelling.elo import EloParameters, brier_score, build_elo, elo_probabilities, expected_score
from src.modelling.simulation import simulate_season


def make_match():
    return pd.DataFrame([{
        "match_id": 1,
        "league_shortcut": "bl1",
        "season_start_year": 2024,
        "matchday": 1,
        "kickoff_utc": "2024-08-20T18:30:00Z",
        "home_team_id": 1,
        "away_team_id": 2,
        "home_goals_ft": 2,
        "away_goals_ft": 1,
        "is_finished": True,
    }])


def test_equal_ratings_expect_equal_probability():
    assert abs(expected_score(1500, 1500) - 0.5) < 1e-9


def test_elo_produces_two_team_rows():
    ratings = build_elo(make_match(), EloParameters())
    assert len(ratings) == 2
    assert set(ratings["team_id"]) == {1, 2}


def test_elo_updates_match():
    ratings = build_elo(make_match(), EloParameters(k=20, home_bonus=65))
    home = ratings[ratings.team_id == 1].iloc[0]
    assert home.rating_after > home.rating_before


def test_probability_sum_is_one():
    probabilities = elo_probabilities(1500, 1500)
    assert abs(probabilities.sum() - 1.0) < 1e-9


def test_brier_score_perfect_predictions():
    actual = np.array([0, 1, 2])
    predicted = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1]], dtype=float)
    assert brier_score(actual, predicted) == 0.0


def test_simulation_is_vectorized_and_reproducible():
    fixtures = pd.DataFrame([{"home_team_id": 1, "away_team_id": 2}])
    one = simulate_season(fixtures, {1: 1600, 2: 1500}, n_sims=100, seed=7)
    two = simulate_season(fixtures, {1: 1600, 2: 1500}, n_sims=100, seed=7)
    pd.testing.assert_frame_equal(one, two)
