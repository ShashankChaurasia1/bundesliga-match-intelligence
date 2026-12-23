# Project report

## Summary

The implementation collected 32 league-seasons for 1. and 2. Bundesliga, cached the raw API responses, and loaded 9,792 matches into the local database. The pipeline passed 12 error and warning quality rules, and repeat incremental runs produced no duplicate match rows.

## Data notes

- Older raw responses use German result names and `resultTypeID=0`; the parser supports both old and newer result formats.
- Missing post-goal score fields are normalized to zero and remain visible in data-quality reporting.
- The 2025/26 season can contain unfinished fixtures, so unfinished-season completeness is reported separately from historical complete seasons.

## Model status

Elo updates are chronological and emit ratings only after a completed match. The test split is not tuned on test seasons by the current implementation; production use should fit `K` and home bonus on 2010–2018 and backtest 2019–2025.

## Reproducibility

Use `python -m src.pipeline --mode full` for a rebuild or `--mode incremental` for a refresh. The Streamlit app reads only SQL and exposes a data-health page for run and quality evidence.
