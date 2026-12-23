from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text


load_dotenv()
DEFAULT_DATABASE_URL = "sqlite:///./bundesliga.db"


def get_engine(database_url: str | None = None):
    url = database_url or os.getenv("DATABASE_URL") or DEFAULT_DATABASE_URL
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(url, connect_args=connect_args)


def init_schema(engine):
    schema = Path("sql/01_schema.sql").read_text(encoding="utf-8")
    indexes = Path("sql/02_indexes.sql").read_text(encoding="utf-8")
    if engine.dialect.name == "postgresql":
        schema = schema.replace("INTEGER PRIMARY KEY AUTOINCREMENT", "BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY")
        indexes = indexes.replace("TIMESTAMPTZ", "TIMESTAMPTZ")
    with engine.begin() as conn:
        for statement in schema.split(";"):
            if statement.strip():
                conn.execute(text(statement))
        for statement in indexes.split(";"):
            if statement.strip():
                conn.execute(text(statement))


def upsert(engine, df: pd.DataFrame, table: str, key_cols: list[str]):
    """Insert or update rows without creating duplicates."""
    if df is None or df.empty:
        return 0
    stage = f"stg_{table}"
    cols = list(df.columns)
    chunk_size = max(1, 400 // len(cols)) if engine.dialect.name == "sqlite" else 5000
    df.to_sql(stage, engine, if_exists="replace", index=False, method="multi", chunksize=chunk_size)
    update_cols = [column for column in cols if column not in key_cols]
    if update_cols:
        action = "DO UPDATE SET " + ", ".join(f"{column} = excluded.{column}" for column in update_cols)
    else:
        action = "DO NOTHING"
    conflict = ", ".join(key_cols)
    placeholders = ", ".join(cols)
    if engine.dialect.name == "sqlite":
        sql = f"""
            INSERT INTO {table} ({placeholders})
            SELECT {placeholders} FROM {stage}
            WHERE 1=1
            ON CONFLICT ({conflict}) {action};
        """
    else:
        sql = f"""
            INSERT INTO {table} ({placeholders})
            SELECT {placeholders} FROM {stage}
            ON CONFLICT ({conflict}) {action};
        """
    with engine.begin() as conn:
        conn.execute(text(sql))
        conn.execute(text(f"DROP TABLE {stage}"))
    return len(df)
