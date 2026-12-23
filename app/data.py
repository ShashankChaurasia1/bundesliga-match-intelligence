from __future__ import annotations

import logging
import os
from pathlib import Path

import pandas as pd
import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from src.load.database import get_engine


@st.cache_resource
def get_db_engine():
    try:
        database_url = st.secrets["DATABASE_URL"]
    except (StreamlitSecretNotFoundError, KeyError):
        database_url = None
    if database_url or os.getenv("DATABASE_URL"):
        return get_engine(database_url)
    snapshot = Path("data/bundesliga_demo.sqlite").resolve().as_posix()
    return get_engine(f"sqlite:///{snapshot}")


@st.cache_data(ttl="15m")
def query(sql: str, params: dict | None = None) -> pd.DataFrame:
    with get_db_engine().connect() as connection:
        return pd.read_sql(text(sql), connection, params=params)


def database_available() -> bool:
    try:
        with get_db_engine().connect() as connection:
            connection.execute(text("SELECT 1 FROM fact_match LIMIT 1"))
        return True
    except SQLAlchemyError:
        logging.getLogger(__name__).exception(
            "Bundesliga database is unavailable or has not been initialized"
        )
        return False
