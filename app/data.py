from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError
from sqlalchemy import text

from src.load.database import get_engine


@st.cache_resource
def get_db_engine():
    try:
        database_url = st.secrets["DATABASE_URL"]
    except (StreamlitSecretNotFoundError, KeyError):
        database_url = None
    return get_engine(database_url)


@st.cache_data(ttl="15m")
def query(sql: str, params: dict | None = None) -> pd.DataFrame:
    with get_db_engine().connect() as connection:
        return pd.read_sql(text(sql), connection, params=params)


def database_available() -> bool:
    try:
        query("SELECT 1", {})
        return True
    except Exception:
        return False
