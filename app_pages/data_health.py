import streamlit as st

from app.data import database_available, query

if not database_available():
    st.info("Load the database before using this page.")
else:
    st.subheader("Recent pipeline runs")
    runs = query("SELECT * FROM etl_run_log ORDER BY run_id DESC LIMIT 20")
    st.dataframe(runs, hide_index=True, alt="Recent pipeline run status and row counts")

    st.subheader("Data-quality checks")
    checks = query("SELECT * FROM dq_results ORDER BY check_id DESC LIMIT 100")
    st.dataframe(checks, hide_index=True, alt="Latest data-quality rule results")

    st.subheader("Points validation exceptions")
    exceptions = query("SELECT * FROM table_validation WHERE points_diff<>0 ORDER BY league_shortcut, season_start_year, team_id")
    st.dataframe(exceptions, hide_index=True, alt="Team seasons whose official and rebuilt points differ")
