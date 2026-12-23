from __future__ import annotations

import json
import time
from pathlib import Path

import requests

BASE_URL = "https://api.openligadb.de"
LEAGUES = ("bl1", "bl2")
SEASONS = range(2010, 2026)


def get_data(path: str, retries: int = 3) -> dict | list | None:
    """Fetch an OpenLigaDB endpoint with retries."""
    for attempt in range(retries):
        try:
            response = requests.get(f"{BASE_URL}/{path}", timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as error:
            if attempt == retries - 1:
                print(f"Failed: {path} -> {error}")
                return None
            time.sleep(2 ** attempt)
        finally:
            time.sleep(1)
    return None


def extract_raw(
    raw_dir: Path | str = Path("data/raw"),
    *,
    mode: str = "full",
    leagues: tuple[str, ...] = LEAGUES,
    seasons: range = SEASONS,
) -> list[Path]:
    """Cache match and official-table API responses locally."""
    raw_dir = Path(raw_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    saved: list[Path] = []

    for league in leagues:
        for season in seasons:
            match_target = raw_dir / f"{league}_{season}.json"
            table_target = raw_dir / f"{league}_{season}_table.json"
            if mode == "incremental" and match_target.exists():
                try:
                    existing = json.loads(match_target.read_text(encoding="utf-8"))
                    if existing and all(match.get("matchIsFinished") for match in existing):
                        if not table_target.exists():
                            table = get_data(f"getbltable/{league}/{season}")
                            if table:
                                table_target.write_text(json.dumps(table), encoding="utf-8")
                        continue
                except json.JSONDecodeError:
                    pass

            matches = get_data(f"getmatchdata/{league}/{season}")
            if matches:
                match_target.write_text(json.dumps(matches), encoding="utf-8")
                saved.append(match_target)
            table = get_data(f"getbltable/{league}/{season}")
            if table:
                table_target.write_text(json.dumps(table), encoding="utf-8")
                saved.append(table_target)
    return saved
