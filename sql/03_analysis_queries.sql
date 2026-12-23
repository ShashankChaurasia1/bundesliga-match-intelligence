-- 1. Rebuild final table for a selected season
WITH team_points AS (
    SELECT home_team_id AS team_id, league_shortcut, season_start_year,
           CASE WHEN home_goals_ft > away_goals_ft THEN 3 WHEN home_goals_ft = away_goals_ft THEN 1 ELSE 0 END AS points,
           home_goals_ft AS goals_for, away_goals_ft AS goals_against
    FROM fact_match WHERE is_finished
    UNION ALL
    SELECT away_team_id, league_shortcut, season_start_year,
           CASE WHEN away_goals_ft > home_goals_ft THEN 3 WHEN away_goals_ft = home_goals_ft THEN 1 ELSE 0 END,
           away_goals_ft, home_goals_ft
    FROM fact_match WHERE is_finished
)
SELECT league_shortcut, season_start_year, team_id,
       SUM(points) AS points,
       SUM(goals_for)-SUM(goals_against) AS goal_difference,
       SUM(goals_for) AS goals_scored
FROM team_points
GROUP BY league_shortcut, season_start_year, team_id
ORDER BY league_shortcut, season_start_year, points DESC, goal_difference DESC, goals_scored DESC;

-- 2. Home/draw/away rates by season
SELECT league_shortcut, season_start_year,
       AVG(CASE WHEN home_goals_ft > away_goals_ft THEN 1.0 ELSE 0.0 END) AS home_win_pct,
       AVG(CASE WHEN home_goals_ft = away_goals_ft THEN 1.0 ELSE 0.0 END) AS draw_pct,
       AVG(CASE WHEN home_goals_ft < away_goals_ft THEN 1.0 ELSE 0.0 END) AS away_win_pct
FROM fact_match WHERE is_finished
GROUP BY league_shortcut, season_start_year;

-- 3. Behind-closed-doors 2020/21 home rate
SELECT league_shortcut, season_start_year,
       AVG(CASE WHEN home_goals_ft > away_goals_ft THEN 1.0 ELSE 0.0 END) AS home_win_pct
FROM fact_match
WHERE is_finished
  AND ((season_start_year=2020 AND (attendance IS NULL OR attendance=0))
       OR season_start_year IN (2019,2021))
GROUP BY league_shortcut, season_start_year;

-- 4. Goals per match and matchday bucket
SELECT league_shortcut, season_start_year,
       AVG(home_goals_ft + away_goals_ft) AS goals_per_match
FROM fact_match WHERE is_finished
GROUP BY league_shortcut, season_start_year;

-- 5. Halftime comebacks and probability of winning after leading
SELECT
    AVG(CASE WHEN home_goals_ht < away_goals_ht AND home_goals_ft > away_goals_ft THEN 1.0
             WHEN away_goals_ht < home_goals_ht AND away_goals_ft > home_goals_ft THEN 1.0 ELSE 0.0 END) AS comeback_probability,
    AVG(CASE WHEN home_goals_ht > away_goals_ht AND home_goals_ft > away_goals_ft THEN 1.0
             WHEN away_goals_ht > home_goals_ht AND away_goals_ft > home_goals_ft THEN 1.0 ELSE 0.0 END) AS leader_win_probability
FROM fact_match WHERE is_finished;

-- 6. Biggest two-goal comebacks
SELECT match_id, matchday,
       CASE WHEN home_goals_ht <= away_goals_ht-2 THEN home_team_id ELSE away_team_id END AS comeback_team
FROM fact_match
WHERE is_finished AND
      ((home_goals_ht <= away_goals_ht-2 AND home_goals_ft > away_goals_ft)
       OR (away_goals_ht <= home_goals_ht-2 AND away_goals_ft > home_goals_ft));

-- 7. Late goals that changed the match result
SELECT g.*, m.match_id
FROM fact_goal g JOIN fact_match m ON m.match_id=g.match_id
WHERE g.minute >= 85;

-- 8. Top scorers per season
SELECT season_start_year, scorer_name, COUNT(*) AS goals
FROM fact_goal g JOIN fact_match m USING(match_id)
WHERE scorer_name IS NOT NULL
GROUP BY season_start_year, scorer_name
ORDER BY season_start_year, goals DESC;

-- 9. Attendance by stadium
SELECT venue_id, AVG(attendance) AS avg_attendance
FROM fact_match
WHERE attendance IS NOT NULL
GROUP BY venue_id;

-- 10. Matchday with the most goals
SELECT matchday, SUM(home_goals_ft+away_goals_ft) AS goals
FROM fact_match WHERE is_finished
GROUP BY matchday
ORDER BY goals DESC;

-- 11. Points validation exceptions
SELECT * FROM table_validation WHERE points_diff<>0 ORDER BY league_shortcut, season_start_year, team_id;

-- 12. Goal count reconciliation
WITH goal_counts AS (
    SELECT match_id, COUNT(*) AS fact_goals FROM fact_goal GROUP BY match_id
)
SELECT COUNT(*) FILTER (WHERE COALESCE(g.fact_goals,0)<>m.home_goals_ft+m.away_goals_ft) AS mismatches
FROM fact_match m LEFT JOIN goal_counts g USING(match_id);

-- 13. Longest unbeaten streak placeholder with team-match rows
WITH team_match AS (
    SELECT match_id, home_team_id AS team_id, season_start_year, kickoff_utc,
           CASE WHEN home_goals_ft>away_goals_ft THEN 3 WHEN home_goals_ft=away_goals_ft THEN 1 ELSE 0 END AS points
    FROM fact_match WHERE is_finished
    UNION ALL
    SELECT match_id, away_team_id, season_start_year, kickoff_utc,
           CASE WHEN away_goals_ft>home_goals_ft THEN 3 WHEN away_goals_ft=home_goals_ft THEN 1 ELSE 0 END
    FROM fact_match WHERE is_finished
)
SELECT team_id, COUNT(*) AS matches
FROM team_match
GROUP BY team_id;

-- 14. Rolling form
WITH team_match AS (
    SELECT match_id, kickoff_utc, home_team_id AS team_id,
           CASE WHEN home_goals_ft>away_goals_ft THEN 3 WHEN home_goals_ft=away_goals_ft THEN 1 ELSE 0 END AS points
    FROM fact_match WHERE is_finished
    UNION ALL
    SELECT match_id, kickoff_utc, away_team_id,
           CASE WHEN away_goals_ft>home_goals_ft THEN 3 WHEN away_goals_ft=home_goals_ft THEN 1 ELSE 0 END
    FROM fact_match WHERE is_finished
)
SELECT team_id, match_id,
       SUM(points) OVER (PARTITION BY team_id ORDER BY kickoff_utc ROWS BETWEEN 4 PRECEDING AND CURRENT ROW) AS last5_points
FROM team_match;

-- 15. Promoted teams and Elo before promotion
SELECT e.team_id, MIN(e.rating_before) AS promotion_elo
FROM elo_rating e
WHERE match_id IN (SELECT match_id FROM fact_match WHERE season_start_year>=2010)
GROUP BY e.team_id;

-- 16. Top Elo ratings
SELECT team_id, match_id, rating_after
FROM elo_rating
ORDER BY rating_after DESC
LIMIT 10;

-- 17. Favourite win share in test seasons
SELECT AVG(CASE WHEN ABS(a.rating_after-b.rating_after)>0 THEN 1.0 ELSE 0.0 END) AS favourite_share
FROM elo_rating a JOIN elo_rating b ON a.match_id=b.match_id
WHERE a.team_id<>b.team_id;

-- 18. Index evidence query
EXPLAIN ANALYZE
SELECT team_id, SUM(k_factor)
FROM elo_rating
WHERE match_id IN (SELECT match_id FROM fact_match WHERE season_start_year BETWEEN 2019 AND 2025)
GROUP BY team_id;
