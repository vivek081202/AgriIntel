import streamlit as st

# Set page configuration
st.set_page_config(
    page_title="AgriIntel - Climate Impact Analytics",
    page_icon="🌾",
    layout="wide",
    initial_sidebar_state="expanded"
)

pages = {
    "App Navigation": [
        st.Page("home.py", title="Home", icon="🏠", default=True),
    ],
    "Climate Analytics": [
        st.Page("pages/1_📊_EDA.py", title="EDA Dashboard", icon="📊"),
        st.Page("pages/2_🌪️_Extreme_Weather.py", title="Extreme Weather Lab", icon="🌪️"),
        st.Page("pages/3_📈_Forecasting.py", title="Yield Forecasting", icon="📈"),
        st.Page("pages/4_🔬_Correlation_Lab.py", title="Correlation Lab", icon="🔬"),
    ],
    "Decision Support": [
        st.Page("pages/5_🧠_Adaptation.py", title="Adaptation Strategy", icon="🧠")
    ],
    "Data & Admin": [
        st.Page("pages/8_💾_MongoDB_Analytics.py", title="MongoDB Analytics", icon="💾"),
        st.Page("pages/7_🗂️_Admin_Panel.py", title="Admin Panel", icon="🗂️"),
    ],
}

pg = st.navigation(pages)
pg.run()
