# Bundesliga Match Intelligence

## Project report

**Prepared:** 24 December 2026
**Domain:** Sports analytics — German football
**Data source:** OpenLigaDB public API
**Live dashboard:** [bundesligamatchintelligence.streamlit.app](https://bundesligamatchintelligence.streamlit.app/)
**Source repository:** [ShashankChaurasia1/bundesliga-match-intelligence](https://github.com/ShashankChaurasia1/bundesliga-match-intelligence)

## Executive summary

This project collects Bundesliga match data, flattens the API's nested JSON into relational tables, calculates standings and Elo ratings, and presents SQL-backed results in a Streamlit dashboard. A bundled SQLite snapshot makes the published dashboard usable without a separate hosted database. The pipeline can also use PostgreSQL through `DATABASE_URL`.

The database snapshot contains **9,792 matches** from **32 league-seasons** (2010/11 through 2025/26): 4,896 matches per division and 306 per league-season. It includes 55 distinct teams, 27,983 goal events, and 19,584 team-match Elo observations. The analysis found a clear home advantage in both divisions, but also exposed data issues requiring explicit documentation: 18 official-table comparisons are invalid because the 2. Bundesliga 2010 table response contains zero points for every club, and 368 match goal-event counts do not reconcile with final scores.

The application and core data/model modules are implemented and the test suite passes. The capstone is **not yet a fully evaluated forecasting system**: Elo parameters have not been fitted on the requested training years, the test-season Brier/calibration metrics are not produced, and no Monte Carlo simulation results have been persisted.

## Scope and architecture

The collection range is start years 2010–2025 for `bl1` and `bl2`. Match data and official table responses are cached as JSON under `data/raw/`. The extraction code observes a one-second delay, retries failed HTTP requests, and can skip cached finished seasons in incremental mode.

The transformation layer extracts teams, venues, matches, halftime/full-time scores, and goal events. It handles multiple OpenLigaDB result-name formats, including older German names where `resultTypeID` is zero. The relational model is defined in `sql/01_schema.sql` and includes league, team, venue, match, goal, official-table validation, Elo, simulation, ETL-log, and quality-result tables.

The pipeline in `src/pipeline.py` coordinates extraction, transformation, upserts, official-table comparison, Elo updates, and quality checks. The dashboard in `streamlit_app.py` has pages for the overview, time-machine table, match predictor, Elo history, home advantage, and data health. Dashboard queries use SQL and Streamlit data caching; the app does not call the football API.

### Data storage and deployment

- The deployed app uses `data/bundesliga_demo.sqlite`, a read-only dashboard snapshot included in the repository.
- A PostgreSQL database can be selected by setting `DATABASE_URL` locally or in Streamlit secrets.
- The raw JSON cache and local working database are excluded from Git; the compact derived dashboard snapshot is tracked so the public app works without separate database provisioning.

## Dataset profile

| Measure | Snapshot value |
|---|---:|
| League-seasons | 32 |
| Matches | 9,792 |
| Finished matches with full-time scores | 9,792 |
| Teams | 55 |
| Goal-event rows | 27,983 |
| Elo team-match rows | 19,584 |
| Official-table validation rows | 576 |
| ETL run-log rows in snapshot | 8 |
| Stored quality-check results in snapshot | 39 |

Every league-season in this snapshot has 306 matches marked finished. The 2025/26 label is the OpenLigaDB season starting in 2025.

## Findings

### Home advantage and scoring

Rates below aggregate finished matches across all 16 seasons in each division.

| League | Home wins | Draws | Away wins | Mean goals per match |
|---|---:|---:|---:|---:|
| 1. Bundesliga | 44.69% | 24.45% | 30.86% | 3.026 |
| 2. Bundesliga | 43.36% | 27.49% | 29.15% | 2.796 |

The lowest single-season home-win rate in the 1. Bundesliga was **38.56% in 2024/25**. In the 2. Bundesliga it was **38.89% in 2021/22**.

For the behind-closed-doors comparison, attendance of zero or missing is used as the assignment's proxy; missing attendance is not proof that a stadium was empty.

| 1. Bundesliga season | Matches | Zero/missing attendance | Home-win rate, all matches | Home-win rate in zero/missing group |
|---|---:|---:|---:|---:|
| 2019/20 | 306 | 237 | 40.20% | 40.51% |
| 2020/21 | 306 | 295 | 42.16% | 41.02% |
| 2021/22 | 306 | 305 | 46.73% | 46.89% |

This descriptive comparison does not establish that attendance caused the differences. Attendance completeness and season-to-season variation are confounders.

### Rebuilt champions

Standings are calculated from finished matches using three points for a win and one for a draw, ranked by points, goal difference, and goals scored.

| Season | 1. Bundesliga champion | 2. Bundesliga leader |
|---|---|---|
| 2010/11 | Borussia Dortmund | Hertha BSC |
| 2011/12 | Borussia Dortmund | SpVgg Greuther Fürth |
| 2012/13 | FC Bayern München | Hertha BSC |
| 2013/14 | FC Bayern München | 1. FC Köln |
| 2014/15 | FC Bayern München | FC Ingolstadt 04 |
| 2015/16 | FC Bayern München | SC Freiburg |
| 2016/17 | FC Bayern München | VfB Stuttgart |
| 2017/18 | FC Bayern München | Fortuna Düsseldorf |
| 2018/19 | FC Bayern München | 1. FC Köln |
| 2019/20 | FC Bayern München | DSC Arminia Bielefeld |
| 2020/21 | FC Bayern München | VfL Bochum |
| 2021/22 | FC Bayern München | FC Schalke 04 |
| 2022/23 | FC Bayern München | 1. FC Heidenheim 1846 |
| 2023/24 | Bayer 04 Leverkusen | FC St. Pauli |
| 2024/25 | FC Bayern München | 1. FC Köln |
| 2025/26 | FC Bayern München | FC Schalke 04 |

These are computed from the downloaded match results. In particular, the second-division 2010/11 champion shown here must not be validated against the loaded official table response, which returned zero points for all teams.

### Data-quality findings

**Official points comparison:** 576 team-season rows were loaded. There are 18 non-zero differences, all in `bl2` for start year 2010. The official values are zero for all 18 clubs while the match-derived values range from 20 to 74 points. This pattern indicates an unusable/empty official-table API response, not 18 independently verified points deductions. That league-season must be treated as an API ground-truth exception.

**Goal-event reconciliation:** 368 of 9,792 finished matches (**3.76%**) have a number of goal rows different from the full-time score total.

| League | Mismatches | Share |
|---|---:|---:|
| 1. Bundesliga | 101 / 4,896 | 2.06% |
| 2. Bundesliga | 267 / 4,896 | 5.45% |

In 264 mismatches, fewer goal events were recorded than the final score implies; 152 of those matches have no goal-event rows despite a non-zero final score. The remaining 104 contain more goal-event rows than the score total. This is consistent with incomplete or inconsistent volunteer-entered event data, but individual causes have not been audited. A match with missing event detail is retained in the match table.

The pipeline currently records 13 quality checks per quality run. Checks cover duplicate keys, home/away identity, score validity, matchday bounds, missing kickoff/final scores, goal foreign keys and score fields, Elo validity/range, season match counts, and duplicate goal IDs. The snapshot contains 39 stored check results from three recorded check runs.

### Matchday scoring

The largest total goal count in one league-season matchday in the snapshot was **46 goals**, in 2. Bundesliga matchday 32 of 2020/21.

## Elo and simulation status

The Elo module processes matches in kickoff order, writes pre- and post-match ratings, applies a home bonus, and adjusts the rating change by goal difference. The current default parameters are **K = 20** and **home bonus = 65 rating points**.

These are demonstration defaults, **not fitted parameters**. The project has not yet completed the required training-only fit on 2010–2018, holdout evaluation on 2019–2025, historical Brier score, calibration table, or favourite-win share. The current predictor uses stored Elo values to illustrate three-way probabilities; it is not evidence of tested predictive performance.

The simulation module contains Poisson-based fixture sampling and produces per-team expected points/title/top-four/relegation fields. However, the pipeline does not yet execute simulations and the snapshot has **zero `sim_results` rows**. The current simulation implementation also still loops over individual simulations for ranking, so it needs further vectorization before it meets the strict performance requirement.

## Reproducibility and validation

From the project root:

```powershell
.\.venv\Scripts\Activate.ps1
pytest -q
python -m src.pipeline --mode full
streamlit run streamlit_app.py
```

Use `--mode incremental` to refresh cached data. The latest local verification passed **12 tests**, covering parser/result-type behavior, UTC parsing, Elo updates/probability properties, deterministic simulation output, and a hand-calculated standings query. A dedicated automated test proving pre-kickoff Elo leakage prevention is still needed.

The query file `sql/03_analysis_queries.sql` contains starter queries corresponding to the assignment's 18 analysis tasks. Some are scaffolds rather than final audited analyses. No before/after `EXPLAIN ANALYZE` benchmark has been recorded, so no performance claim is made here.

## Limitations and next steps

1. Re-fetch or mark the 2. Bundesliga 2010/11 official table as unavailable; do not treat its all-zero response as a valid ground truth.
2. Audit goal-event discrepancies, retain match scores, and document the per-match causes where the API permits.
3. Fit Elo K/home-advantage parameters only on the training seasons; add an explicit time-order leakage test.
4. Implement a time-based holdout report with Brier score and calibration.
5. Vectorize ranking in the simulator, run 10,000 simulations, and persist the results.
6. Complete and verify the SQL analyses, add the promoted-team/rolling-form/streak analyses, and collect `EXPLAIN ANALYZE` timings before and after an index.
7. Make goal replacement atomic with the associated match load, and strengthen incremental refresh to compare `lastUpdateDateTime` for changed finished fixtures.
