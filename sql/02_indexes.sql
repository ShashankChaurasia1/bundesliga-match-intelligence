CREATE INDEX IF NOT EXISTS idx_fact_match_season_day ON fact_match(season_start_year, league_shortcut, matchday);
CREATE INDEX IF NOT EXISTS idx_fact_match_kickoff ON fact_match(kickoff_utc);
CREATE INDEX IF NOT EXISTS idx_fact_match_home_team ON fact_match(home_team_id);
CREATE INDEX IF NOT EXISTS idx_fact_match_away_team ON fact_match(away_team_id);
CREATE INDEX IF NOT EXISTS idx_fact_goal_match ON fact_goal(match_id);
