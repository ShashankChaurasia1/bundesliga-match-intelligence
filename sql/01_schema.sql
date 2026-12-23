CREATE TABLE IF NOT EXISTS dim_league (
    league_shortcut VARCHAR(10) PRIMARY KEY,
    league_name VARCHAR(100) NOT NULL,
    tier SMALLINT NOT NULL CHECK (tier IN (1, 2))
);
CREATE TABLE IF NOT EXISTS dim_team (
    team_id INTEGER PRIMARY KEY,
    team_name VARCHAR(100) NOT NULL,
    short_name VARCHAR(50),
    icon_url VARCHAR(300)
);
CREATE TABLE IF NOT EXISTS dim_venue (
    venue_id INTEGER PRIMARY KEY,
    city VARCHAR(100),
    stadium VARCHAR(150)
);
CREATE TABLE IF NOT EXISTS fact_match (
    match_id INTEGER PRIMARY KEY,
    league_shortcut VARCHAR(10) NOT NULL REFERENCES dim_league(league_shortcut),
    season_start_year SMALLINT NOT NULL,
    matchday SMALLINT NOT NULL CHECK (matchday BETWEEN 1 AND 34),
    kickoff_utc TIMESTAMPTZ NOT NULL,
    home_team_id INTEGER NOT NULL REFERENCES dim_team(team_id),
    away_team_id INTEGER NOT NULL REFERENCES dim_team(team_id),
    home_goals_ht SMALLINT,
    away_goals_ht SMALLINT,
    home_goals_ft SMALLINT,
    away_goals_ft SMALLINT,
    is_finished BOOLEAN NOT NULL,
    attendance INTEGER,
    venue_id INTEGER REFERENCES dim_venue(venue_id),
    last_update_utc TIMESTAMPTZ,
    CHECK (home_team_id <> away_team_id),
    CHECK (home_goals_ft >= 0 AND away_goals_ft >= 0),
    UNIQUE (league_shortcut, season_start_year, home_team_id, away_team_id)
);

CREATE TABLE IF NOT EXISTS fact_goal (
    goal_id INTEGER PRIMARY KEY,
    match_id INTEGER NOT NULL REFERENCES fact_match(match_id),
    minute SMALLINT,
    scorer_id INTEGER,
    scorer_name VARCHAR(100),
    score_home_after SMALLINT NOT NULL,
    score_away_after SMALLINT NOT NULL,
    is_penalty BOOLEAN NOT NULL,
    is_own_goal BOOLEAN NOT NULL,
    is_overtime BOOLEAN NOT NULL
);

CREATE TABLE IF NOT EXISTS table_validation (
    league_shortcut VARCHAR(10) NOT NULL REFERENCES dim_league(league_shortcut),
    season_start_year SMALLINT NOT NULL,
    team_id INTEGER NOT NULL REFERENCES dim_team(team_id),
    official_points INTEGER NOT NULL,
    computed_points INTEGER NOT NULL,
    points_diff INTEGER NOT NULL,
    PRIMARY KEY (league_shortcut, season_start_year, team_id)
);

CREATE TABLE IF NOT EXISTS elo_rating (
    team_id INTEGER NOT NULL REFERENCES dim_team(team_id),
    match_id INTEGER NOT NULL REFERENCES fact_match(match_id),
    rating_before NUMERIC(10,3) NOT NULL,
    rating_after NUMERIC(10,3) NOT NULL,
    k_factor NUMERIC(10,3) NOT NULL,
    PRIMARY KEY (team_id, match_id)
);

CREATE TABLE IF NOT EXISTS sim_results (
    league_shortcut VARCHAR(10) NOT NULL REFERENCES dim_league(league_shortcut),
    season_start_year SMALLINT NOT NULL,
    as_of_matchday SMALLINT NOT NULL,
    team_id INTEGER NOT NULL REFERENCES dim_team(team_id),
    expected_points NUMERIC(5,1) NOT NULL,
    p_title NUMERIC(5,4) NOT NULL,
    p_top4 NUMERIC(5,4) NOT NULL,
    p_relegation NUMERIC(5,4) NOT NULL,
    n_sims INTEGER NOT NULL,
    run_at TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (league_shortcut, season_start_year, as_of_matchday, team_id)
);

CREATE TABLE IF NOT EXISTS etl_run_log (
    run_id INTEGER PRIMARY KEY AUTOINCREMENT,
    pipeline_step VARCHAR(100) NOT NULL,
    started_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    finished_at TIMESTAMP,
    status VARCHAR(20) NOT NULL CHECK (status IN ('RUNNING','SUCCESS','FAILED')),
    rows_extracted INTEGER,
    rows_loaded INTEGER,
    watermark TEXT,
    error_message TEXT
);

CREATE TABLE IF NOT EXISTS dq_results (
    check_id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id INTEGER REFERENCES etl_run_log(run_id),
    rule_name VARCHAR(150) NOT NULL,
    table_name VARCHAR(100) NOT NULL,
    severity VARCHAR(10) NOT NULL CHECK (severity IN ('ERROR','WARN')),
    passed BOOLEAN NOT NULL,
    failed_rows INTEGER NOT NULL DEFAULT 0,
    checked_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
