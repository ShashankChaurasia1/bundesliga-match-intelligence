# Bundesliga Match Intelligence

An end-to-end sports analytics project that collects OpenLigaDB data for 1. Bundesliga and 2. Bundesliga, loads it into PostgreSQL, rebuilds official tables, calculates Elo ratings, and provides a SQL-only Streamlit dashboard.

## Features

- 32 league-season raw match files plus official tables
- Dimensional PostgreSQL schema with upserts and goal replacement
- 18 analysis queries and validation against official points
- Elo model with kickoff-order updates and no pre-kickoff leakage
- Vectorized Monte Carlo season simulator
- 12+ stored data-quality rules and pipeline run logs
- Interactive Streamlit pages

## Setup

### Local SQLite fallback

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m src.pipeline --mode full
streamlit run streamlit_app.py
```

### PostgreSQL with Docker

```powershell
docker compose up -d
Copy-Item .env.example .env
python -m src.pipeline --mode full
streamlit run streamlit_app.py
```

If Docker is unavailable, install PostgreSQL locally and update `DATABASE_URL` in `.env`.

## Commands

- Full rebuild: `python -m src.pipeline --mode full`
- Incremental refresh: `python -m src.pipeline --mode incremental`
- Tests: `pytest -q`
- Dashboard: `streamlit run streamlit_app.py`

## Project structure

- `src/extract`: API/cache extraction
- `src/transform`: nested JSON flattening
- `src/load`: schema and upserts
- `src/quality`: data-quality rules
- `src/modelling`: Elo and simulation
- `sql`: schema, indexes, and 18 analysis queries
- `app_pages`: SQL-only Streamlit pages
- `docs`: report and project evidence

## Data and API

Raw files are cached in `data/raw` and rebuildable without further API calls. The pipeline waits one second between API calls and retries transient failures.

## Streamlit Community Cloud deployment

1. Push this project to a GitHub repository.
2. Select this repository, branch, and `streamlit_app.py` as the app entry point in Streamlit Community Cloud.

The app includes a compact SQLite snapshot for a working read-only dashboard without extra infrastructure. To use a live PostgreSQL database instead, provision one accessible from Streamlit Community Cloud and add a secret named `DATABASE_URL` in the app settings, for example:

   ```toml
   DATABASE_URL = "postgresql+psycopg2://USER:PASSWORD@HOST:5432/DATABASE"
   ```

Then run `python -m src.pipeline --mode full` against that PostgreSQL database before deploying, so the app has the full schema and data to read.

Never commit `.streamlit/secrets.toml`, `.env`, or database credentials. The app reads its production database URL from Streamlit secrets and continues using `DATABASE_URL` or local SQLite during local development.
