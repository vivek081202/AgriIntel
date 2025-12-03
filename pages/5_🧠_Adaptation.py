import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from sklearn.ensemble import RandomForestRegressor
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))
from db_connection import load_climate_data

#st.set_page_config(page_title="Adaptation Strategy", page_icon="🧠", layout="wide")

# Custom CSS
st.markdown("""
<style>
    .strategy-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1.5rem;
        border-radius: 10px;
        color: white;
        margin: 1rem 0;
    }
    .impact-positive {
        background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
    }
    .impact-negative {
        background: linear-gradient(135deg, #fa709a 0%, #fee140 100%);
    }
</style>
""", unsafe_allow_html=True)

st.title("🧠 Climate Adaptation Strategy Simulator")
st.markdown("### Test Adaptation Scenarios and Predict Agricultural Outcomes")

# Load data and train model
@st.cache_resource
def load_adaptation_model():
    """Load data and train prediction model"""
    df = load_climate_data()
    
    if df.empty:
        return None, None, None
    
    # Prepare features
    feature_cols = ['Average_Temperature_C', 'Total_Precipitation_mm', 'CO2_Emissions_MT']
    
    # Add optional features
    for col in ['Fertilizer_Use_KG_per_HA', 'Pesticide_Use_KG_per_HA', 'Irrigation_Access_Pct']:
        if col in df.columns:
            feature_cols.append(col)
    
    X = df[feature_cols].fillna(df[feature_cols].mean())
    y = df['Crop_Yield_MT_per_HA'].fillna(df['Crop_Yield_MT_per_HA'].mean())
    
    model = RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1)
    model.fit(X, y)
    
    # Calculate baseline statistics
    baseline_stats = {
        'avg_temp': df['Average_Temperature_C'].mean(),
        'avg_rainfall': df['Total_Precipitation_mm'].mean(),
        'avg_co2': df['CO2_Emissions_MT'].mean(),
        'avg_yield': y.mean()
    }
    
    return model, feature_cols, baseline_stats

model, feature_cols, baseline_stats = load_adaptation_model()

if model is None:
    st.error("⚠️ Unable to load model. Please ensure data is available.")
    st.stop()

st.success("✅ Adaptation simulator ready!")

# Display baseline
st.markdown("---")
st.markdown("## 📊 Current Baseline Conditions")

col_base1, col_base2, col_base3, col_base4 = st.columns(4)

with col_base1:
    st.metric("🌡️ Avg Temperature", f"{baseline_stats['avg_temp']:.1f}°C")

with col_base2:
    st.metric("💧 Avg Rainfall", f"{baseline_stats['avg_rainfall']:.0f} mm")

with col_base3:
    st.metric("🏭 Avg CO₂", f"{baseline_stats['avg_co2']:.1f} MT")

with col_base4:
    st.metric("🌾 Avg Yield", f"{baseline_stats['avg_yield']:.2f} MT/HA")

# Scenario Configuration
st.markdown("---")
st.markdown("## 🌍 Climate Change Scenario Builder")

st.info("💡 Adjust climate parameters to simulate future conditions and test adaptation strategies")

tab1, tab2 = st.tabs(["🌡️ Climate Scenarios", "🌾 Adaptation Measures"])

with tab1:
    st.markdown("### Climate Variables (Year 2050 Projections)")
    
    col_scenario1, col_scenario2 = st.columns(2)
    
    with col_scenario1:
        temp_scenario = st.radio(
            "🌡️ Temperature Scenario",
            ["Optimistic (+1.5°C)", "Moderate (+2.5°C)", "Pessimistic (+4.0°C)", "Custom"],
            help="IPCC projected temperature increases by 2050"
        )
        
        if temp_scenario == "Custom":
            temp_change = st.slider("Temperature Change (°C)", -2.0, 6.0, 2.5, 0.1)
        else:
            temp_map = {
                "Optimistic (+1.5°C)": 1.5,
                "Moderate (+2.5°C)": 2.5,
                "Pessimistic (+4.0°C)": 4.0
            }
            temp_change = temp_map[temp_scenario]
            st.info(f"Temperature change: +{temp_change}°C")
    
    with col_scenario2:
        rainfall_scenario = st.radio(
            "💧 Rainfall Scenario",
            ["Increase (+20%)", "Stable (±5%)", "Decrease (-20%)", "Custom"],
            help="Projected changes in precipitation patterns"
        )
        
        if rainfall_scenario == "Custom":
            rainfall_change = st.slider("Rainfall Change (%)", -50, 50, 0, 5)
        else:
            rain_map = {
                "Increase (+20%)": 20,
                "Stable (±5%)": 0,
                "Decrease (-20%)": -20
            }
            rainfall_change = rain_map[rainfall_scenario]
            st.info(f"Rainfall change: {rainfall_change:+d}%")
    
    # CO2 projection
    co2_change = st.slider(
        "🏭 CO₂ Emissions Change (%)",
        -50, 100, 30, 5,
        help="Projected change in atmospheric CO₂ levels"
    )

with tab2:
    st.markdown("### Adaptation Measures")
    
    col_adapt1, col_adapt2 = st.columns(2)
    
    with col_adapt1:
        irrigation_improvement = st.slider(
            "💧 Irrigation Access Improvement (%)",
            0, 100, 20, 5,
            help="Increase in irrigation infrastructure"
        ) if 'Irrigation_Access_Pct' in feature_cols else 0
        
        fertilizer_optimization = st.slider(
            "🌱 Fertilizer Use Adjustment (%)",
            -30, 50, 10, 5,
            help="Optimize fertilizer application"
        ) if 'Fertilizer_Use_KG_per_HA' in feature_cols else 0
    
    with col_adapt2:
        pesticide_efficiency = st.slider(
            "🐛 Pesticide Efficiency (%)",
            -20, 30, 5, 5,
            help="Improved pest management"
        ) if 'Pesticide_Use_KG_per_HA' in feature_cols else 0
        
        technology_factor = st.slider(
            "🤖 Technology Adoption Factor",
            0.8, 1.5, 1.0, 0.05,
            help="Overall technology and practice improvement multiplier"
        )

# Run Simulation
st.markdown("---")

if st.button("🚀 Run Adaptation Simulation", type="primary", use_container_width=True):
    
    # Scenario WITHOUT adaptation
    scenario_no_adapt = {
        'Average_Temperature_C': baseline_stats['avg_temp'] + temp_change,
        'Total_Precipitation_mm': baseline_stats['avg_rainfall'] * (1 + rainfall_change/100),
        'CO2_Emissions_MT': baseline_stats['avg_co2'] * (1 + co2_change/100)
    }
    
    # Scenario WITH adaptation
    scenario_with_adapt = scenario_no_adapt.copy()
    
    if 'Irrigation_Access_Pct' in feature_cols:
        scenario_no_adapt['Irrigation_Access_Pct'] = 50  # baseline
        scenario_with_adapt['Irrigation_Access_Pct'] = min(100, 50 + irrigation_improvement)
    
    if 'Fertilizer_Use_KG_per_HA' in feature_cols:
        scenario_no_adapt['Fertilizer_Use_KG_per_HA'] = 100  # baseline
        scenario_with_adapt['Fertilizer_Use_KG_per_HA'] = 100 * (1 + fertilizer_optimization/100)
    
    if 'Pesticide_Use_KG_per_HA' in feature_cols:
        scenario_no_adapt['Pesticide_Use_KG_per_HA'] = 5  # baseline
        scenario_with_adapt['Pesticide_Use_KG_per_HA'] = 5 * (1 + pesticide_efficiency/100)
    
    # Make predictions
    df_no_adapt = pd.DataFrame([scenario_no_adapt])
    df_with_adapt = pd.DataFrame([scenario_with_adapt])
    
    yield_no_adapt = model.predict(df_no_adapt)[0]
    yield_with_adapt = model.predict(df_with_adapt)[0] * technology_factor
    
    # Calculate impacts
    baseline_yield = baseline_stats['avg_yield']
    impact_no_adapt = yield_no_adapt - baseline_yield
    impact_with_adapt = yield_with_adapt - baseline_yield
    adaptation_benefit = yield_with_adapt - yield_no_adapt
    
    # Display results
    st.markdown("---")
    st.markdown("## 🎯 Simulation Results")
    
    col_res1, col_res2, col_res3 = st.columns(3)
    
    with col_res1:
        st.markdown(f"""
        <div class="strategy-card">
            <h3>📊 Baseline (Current)</h3>
            <h1>{baseline_yield:.2f}</h1>
            <p>MT/HA</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col_res2:
        impact_class = "impact-negative" if impact_no_adapt < 0 else "impact-positive"
        st.markdown(f"""
        <div class="strategy-card {impact_class}">
            <h3>⚠️ Without Adaptation</h3>
            <h1>{yield_no_adapt:.2f}</h1>
            <p>MT/HA ({impact_no_adapt:+.2f})</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col_res3:
        adapt_class = "impact-positive" if adaptation_benefit > 0 else "impact-negative"
        st.markdown(f"""
        <div class="strategy-card {adapt_class}">
            <h3>✅ With Adaptation</h3>
            <h1>{yield_with_adapt:.2f}</h1>
            <p>MT/HA ({impact_with_adapt:+.2f})</p>
        </div>
        """, unsafe_allow_html=True)
    
    # Comparison visualization
    st.markdown("### 📈 Scenario Comparison")
    
    fig = go.Figure()
    
    scenarios = ['Baseline', 'Without Adaptation', 'With Adaptation']
    yields = [baseline_yield, yield_no_adapt, yield_with_adapt]
    colors = ['#3498db', '#e74c3c', '#2ecc71']
    
    fig.add_trace(go.Bar(
        x=scenarios,
        y=yields,
        text=[f'{y:.2f}' for y in yields],
        textposition='auto',
        marker_color=colors
    ))
    
    fig.update_layout(
        title='Yield Comparison Across Scenarios',
        yaxis_title='Crop Yield (MT/HA)',
        xaxis_title='Scenario',
        height=400
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Impact analysis
    st.markdown("---")
    st.markdown("### 💡 Impact Analysis")
    
    adaptation_benefit_pct = (adaptation_benefit / yield_no_adapt) * 100
    
    if adaptation_benefit > 0:
        st.success(f"""
        ✅ **Adaptation strategies show positive impact!**
        
        - **Climate Change Impact (no adaptation)**: {impact_no_adapt:.2f} MT/HA ({(impact_no_adapt/baseline_yield)*100:+.1f}%)
        - **Adaptation Benefit**: +{adaptation_benefit:.2f} MT/HA (+{adaptation_benefit_pct:.1f}%)
        - **Net Change with Adaptation**: {impact_with_adapt:.2f} MT/HA ({(impact_with_adapt/baseline_yield)*100:+.1f}%)
        
        **Recommendation**: Implement these adaptation measures to mitigate climate impacts and maintain productivity.
        """)
    else:
        st.warning(f"""
        ⚠️ **Current adaptation strategies show limited benefit**
        
        - **Climate Change Impact**: {impact_no_adapt:.2f} MT/HA ({(impact_no_adapt/baseline_yield)*100:+.1f}%)
        - **Adaptation Benefit**: {adaptation_benefit:.2f} MT/HA ({adaptation_benefit_pct:+.1f}%)
        
        **Recommendation**: Consider additional or alternative adaptation strategies.
        """)
    
    # Adaptive recommendations
    st.markdown("---")
    st.markdown("### 🌱 Recommended Adaptation Actions")
    
    col_rec1, col_rec2 = st.columns(2)
    
    with col_rec1:
        st.markdown("""
        #### Immediate Actions (1-2 years)
        - 🌾 **Crop Variety Selection**: Switch to heat/drought-resistant varieties
        - 💧 **Water Management**: Implement drip irrigation and rainwater harvesting
        - 🌱 **Soil Health**: Increase organic matter through composting
        - 🐛 **Integrated Pest Management**: Reduce pesticide dependency
        """)
    
    with col_rec2:
        st.markdown("""
        #### Long-term Strategies (3-10 years)
        - 🔄 **Crop Diversification**: Rotate crops and introduce climate-resilient species
        - 🤖 **Precision Agriculture**: Adopt IoT and AI-based farming technologies
        - 🌳 **Agroforestry**: Integrate trees for microclimate regulation
        - 🎓 **Knowledge Transfer**: Farmer training programs on adaptive practices
        """)
    
    # Economic analysis
    st.markdown("---")
    st.markdown("### 💰 Economic Impact Projection")
    
    price_per_mt = st.number_input(
        "Market Price per MT ($)",
        min_value=100.0,
        max_value=1000.0,
        value=300.0,
        step=10.0
    )
    
    farm_size_ha = st.number_input(
        "Farm Size (Hectares)",
        min_value=1.0,
        max_value=1000.0,
        value=10.0,
        step=1.0
    )
    
    # Calculate revenues
    revenue_baseline = baseline_yield * price_per_mt * farm_size_ha
    revenue_no_adapt = yield_no_adapt * price_per_mt * farm_size_ha
    revenue_with_adapt = yield_with_adapt * price_per_mt * farm_size_ha
    
    loss_without_adapt = revenue_no_adapt - revenue_baseline
    gain_with_adapt = revenue_with_adapt - revenue_no_adapt
    
    col_econ1, col_econ2, col_econ3 = st.columns(3)
    
    with col_econ1:
        st.metric("📊 Baseline Revenue", f"${revenue_baseline:,.0f}")
    
    with col_econ2:
        st.metric(
            "⚠️ Revenue Without Adaptation",
            f"${revenue_no_adapt:,.0f}",
            f"${loss_without_adapt:+,.0f}"
        )
    
    with col_econ3:
        st.metric(
            "✅ Revenue With Adaptation",
            f"${revenue_with_adapt:,.0f}",
            f"${gain_with_adapt:+,.0f}"
        )
    
    if gain_with_adapt > 0:
        st.success(f"""
        💡 **Economic Benefit**: Adaptation strategies could generate an additional 
        **${gain_with_adapt:,.0f}** per year compared to no adaptation, 
        protecting against climate-induced losses of **${abs(loss_without_adapt):,.0f}**.
        """)

# Pre-defined scenarios
st.markdown("---")
st.markdown("## 📚 Pre-defined Climate Scenarios")

with st.expander("🌍 IPCC Standard Scenarios"):
    st.markdown("""
    ### RCP (Representative Concentration Pathway) Scenarios
    
    **RCP 2.6 (Optimistic):**
    - Temperature: +1.5°C by 2050
    - Rainfall: ±5% variation
    - CO₂: +15%
    - Strong mitigation efforts
    
    **RCP 4.5 (Moderate):**
    - Temperature: +2.5°C by 2050
    - Rainfall: -10% to +10%
    - CO₂: +30%
    - Some mitigation efforts
    
    **RCP 8.5 (Pessimistic):**
    - Temperature: +4.0°C by 2050
    - Rainfall: -20% to +20%
    - CO₂: +60%
    - Business as usual
    """)

# Footer
st.markdown("---")
st.info("""
🔬 **Methodology**: This simulator uses machine learning models trained on historical climate-agriculture data to project future outcomes under different climate scenarios and adaptation strategies. Results are estimates based on historical patterns and should be used for planning purposes.
""")

st.warning("⚠️ **Note**: Actual outcomes may vary based on local conditions, policy interventions, and unforeseen climate events.")