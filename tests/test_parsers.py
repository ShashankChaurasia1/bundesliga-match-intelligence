import json
from pathlib import Path

from src.transform.clean import flatten_matches, flatten_official_tables, parse_utc


def write_match(path: Path):
    match = {
        "matchID": 123,
        "matchIsFinished": True,
        "matchDateTimeUTC": "2024-08-23T18:30:00Z",
        "lastUpdateDateTime": "2024-08-23T20:30:00Z",
        "numberOfViewers": 50000,
        "team1": {"teamId": 1, "teamName": "Home FC", "shortName": "HOME", "teamIconUrl": "home.png"},
        "team2": {"teamId": 2, "teamName": "Away FC", "shortName": "AWAY", "teamIconUrl": "away.png"},
        "location": {"locationID": 10, "locationCity": "Berlin", "locationStadium": "Stadium"},
        "group": {"groupOrderID": 1},
        "matchResults": [
            {"resultName": "Halbzeitergebnis", "resultTypeID": 1, "pointsTeam1": 1, "pointsTeam2": 0},
            {"resultName": "Endergebnis", "resultTypeID": 2, "pointsTeam1": 2, "pointsTeam2": 1},
        ],
        "goals": [{
            "goalID": 99, "matchMinute": 20, "goalGetterID": 7, "goalGetterName": "A. Player",
            "scoreTeam1": 1, "scoreTeam2": 0, "isPenalty": False, "isOwnGoal": False, "isOvertime": False,
        }],
    }
    path.write_text(json.dumps([match]), encoding="utf-8")


def test_parse_utc_returns_timezone():
    value = parse_utc("2024-08-23T18:30:00Z")
    assert value is not None
    assert str(value).endswith("+00:00")


def test_parse_utc_handles_none():
    assert parse_utc(None) is None


def test_flatten_matches_has_dimensions():
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as directory:
        raw = Path(directory)
        write_match(raw / "bl1_2024.json")
        frames = flatten_matches(raw, leagues=("bl1",), seasons=(2024,))
        assert set(frames) == {"leagues", "teams", "venues", "matches", "goals"}
        assert len(frames["matches"]) == 1
        assert len(frames["goals"]) == 1


def test_final_score_is_not_guessed():
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as directory:
        raw = Path(directory)
        write_match(raw / "bl1_2024.json")
        frame = flatten_matches(raw, leagues=("bl1",), seasons=(2024,))
        match = frame["matches"].iloc[0]
        assert match["home_goals_ft"] == 2
        assert match["away_goals_ft"] == 1
        assert match["home_goals_ht"] == 1
        assert match["away_goals_ht"] == 0


def test_official_table_parser():
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as directory:
        raw = Path(directory)
        (raw / "bl1_2024_table.json").write_text(json.dumps([
            {"teamInfoId": 1, "points": 50},
            {"teamInfoId": 2, "points": 30},
        ]), encoding="utf-8")
        table = flatten_official_tables(raw, leagues=("bl1",), seasons=(2024,))
        assert len(table) == 2
        assert table["official_points"].sum() == 80
