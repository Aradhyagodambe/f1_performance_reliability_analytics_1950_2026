import streamlit as st

st.set_page_config(
    page_title="F1 Analytics (1950–2026)",
    layout="wide",
)

pages = [
    st.Page(
        "app_pages/1_eras_of_dominance.py",
        title="Eras of Dominance",
        default=True,
    ),
    st.Page(
        "app_pages/2_circuits_map.py",
        title="Circuit Explorer",
    ),
    st.Page(
        "app_pages/3_driver_race_craft.py",
        title="Driver Race Craft",
    ),
    st.Page(
        "app_pages/4_pit_wall_strategy.py",
        title="Pit Wall & Strategy",
    ),
]

pg = st.navigation(
    pages,
    position="sidebar",
)
pg.run()
