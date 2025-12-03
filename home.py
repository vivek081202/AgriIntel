import streamlit as st

# Do NOT call set_page_config here (already done in app.py)

# --- Header ---
st.title("🌾 AgriIntel: Climate Impact Analytics")
st.divider()
st.image("Agri.jpg", caption="MongoDB-first climate & agriculture analytics platform for research and decision support.")
st.divider()
col1, col2 = st.columns([1, 3])

with col1:
    st.image(
        "https://img.icons8.com/color/96/000000/leaf.png",
        caption="AgriIntel Platform",
        use_container_width=False,
    )

with col2:
    st.markdown(
        """
        **AgriIntel** is a big-data analytics platform built for:

        - 📊 Understanding how **climate change impacts crop yields**
        - 🌪️ Analyzing **extreme weather events** and risks
        - 📈 Building **ML-based yield forecasts** up to 2050
        - 🧠 Designing and testing **adaptation strategies**
        - 🤖 Providing an **AI assistant** for farmers and policymakers

        Use the navigation (left side) to jump into each module.
        """
    )

st.divider()

# --- Quick Project Overview / KPIs ---
st.subheader("📋 Project Overview")

k1, k2, k3, k4 = st.columns(4)

with k1:
    st.metric("Core Modules", "8")
with k2:
    st.metric("Primary DB", "MongoDB")
with k3:
    st.metric("Forecast Horizon", "2050")
with k4:
    st.metric("Focus", "Climate × Agriculture")

st.caption(
    "AgriIntel is designed to be production-ready, research-friendly, and scalable to millions of records."
)

st.divider()

# --- Module Summary ---
st.subheader("🧩 AgriIntel Modules")

c1, c2 = st.columns(2)

with c1:
    st.markdown("### 📊 EDA Dashboard")
    st.markdown(
        """
        - Explore climate and yield data interactively  
        - Visualize trends in temperature, rainfall, and productivity  
        - Identify patterns across years and regions  
        """
    )

    st.markdown("### 🌪️ Extreme Weather Lab")
    st.markdown(
        """
        - Analyze droughts, floods, heatwaves, and anomalies  
        - Study how extreme events affect crop yields  
        - Support climate risk assessment and resilience planning  
        """
    )

    st.markdown("### 📈 Yield Forecasting")
    st.markdown(
        """
        - Random Forest or other ML models for yield prediction  
        - Scenario-based what-if analysis (e.g., +2°C, -10% rainfall)  
        - Supports long-term planning up to **2050**  
        """
    )

with c2:
    st.markdown("### 🔬 Correlation Lab")
    st.markdown(
        """
        - Correlation between climate variables and yield  
        - Statistical relationship analysis (temperature, rainfall, CO₂, etc.)  
        - Helps build hypotheses for research papers  
        """
    )

    st.markdown("### 🧠 Adaptation Strategy")
    st.markdown(
        """
        - Test different adaptation strategies (crop change, irrigation, etc.)  
        - Compare yield outcomes under multiple climate scenarios  
        - Decision-support for policy and farm-level planning  
        """
    )

    st.markdown("### 🤖 Farmer Assistant")
    st.markdown(
        """
        - AI-powered assistant using your models and analytics  
        - Field-level insights and recommendations (e.g., sowing time, risk level)  
        - Designed to be extendable with more ML/NLP features  
        """
    )

st.markdown("### 💾 MongoDB Analytics & 🗂️ Admin Panel")
st.markdown(
    """
    - **MongoDB Analytics**:  
      Advanced aggregation pipelines, performance monitoring, and query experiments.  

    - **Admin Panel**:  
      Manage datasets, perform CSV imports, CRUD operations, and maintain model/data versions.
    """
)

st.divider()

# --- Tech Stack & Data ---
st.subheader("🛠️ Tech Stack & Data Flow")

t1, t2 = st.columns(2)

with t1:
    st.markdown("#### Tech Stack")
    st.write(
        "- Streamlit for interactive UI\n"
        "- MongoDB for primary data storage & aggregation\n"
        "- Python / ML libraries for modeling (e.g., scikit-learn)\n"
        "- CSV dataset: `climate_change_impact_on_agriculture_2024.csv`\n"
    )

with t2:
    st.markdown("#### Typical Workflow")
    st.write(
        "1. Load raw climate & yield data into MongoDB\n"
        "2. Explore patterns in **EDA** and **Extreme Weather** modules\n"
        "3. Build and validate models in **Forecasting**\n"
        "4. Analyze relationships in **Correlation Lab**\n"
        "5. Design interventions in **Adaptation Strategy**\n"
        "6. Expose insights through **Farmer Assistant** & **Admin Panel**\n"
    )

st.divider()

# --- Quick Start ---
st.subheader("🚀 Quick Start")

st.markdown(
    """
    1. Go to **📊 EDA Dashboard** to get a feel of the data.  
    2. Explore **🌪️ Extreme Weather** to understand risk patterns.  
    3. Open **📈 Yield Forecasting** to see/model future yield scenarios.  
    4. Use **🔬 Correlation Lab** to build insights for research.  
    5. Experiment with **🧠 Adaptation Strategy** and **🤖 Farmer Assistant** for decision support.  
    """
)

st.info("AgriIntel - Developed by Shruti Sharma | Vivek Singh | Mohd. Hamza")
