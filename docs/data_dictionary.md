# Data dictionary

| Table | Key columns | Purpose |
|---|---|---|
| `dim_league` | `league_shortcut` | Bundesliga league metadata |
| `dim_team` | `team_id` | Team names and badges |
| `dim_venue` | `venue_id` | Stadium and city metadata |
| `fact_match` | `match_id` | One match, result, attendance, and venue |
| `fact_goal` | `goal_id` | Goal event and post-goal score |
| `table_validation` | league, season, team | Official versus rebuilt points |
| `elo_rating` | team, match | Rating before and after a match |
| `sim_results` | league, season, matchday, team | Monte Carlo race probabilities |
| `etl_run_log` | `run_id` | Pipeline step status and timing |
| `dq_results` | `check_id` | Stored data-quality outcomes |
