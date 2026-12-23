import streamlit as st

st.set_page_config(
    page_title="Bundesliga Match Intelligence",
    page_icon=":material/sports_soccer:",
    layout="wide",
)

pages = {
    "Overview": [
        st.Page("app_pages/home.py", title="Match overview", icon=":material/dashboard:", help="View season KPIs, match trends, and project status."),
        st.Page("app_pages/time_table.py", title="Time machine table", icon=":material/table_chart:", help="Rebuild the league table at a selected season and matchday."),
    ],
    "Models": [
        st.Page("app_pages/predictor.py", title="Match predictor", icon=":material/calculate:", help="Compare team Elo ratings and predicted match outcomes."),
        st.Page("app_pages/elo.py", title="Elo ratings", icon=":material/ssid_chart:", help="Explore team strength through Elo rating history."),
        st.Page("app_pages/home_advantage.py", title="Home advantage", icon=":material/stadium:", help="Compare home win rates across seasons."),
    ],
    "Operations": [
        st.Page("app_pages/data_health.py", title="Data health", icon=":material/health_and_safety:", help="Review pipeline runs, quality checks, and validation exceptions."),
    ],
}

page = st.navigation(pages, position="sidebar")
st.title(page.title, icon=page.icon)
page.run()
