import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, r2_score, mean_absolute_error
import pickle
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))
from db_connection import load_climate_data, save_prediction

#st.set_page_config(page_title="Forecasting", page_icon="📈", layout="wide")

st.title("📈 Agricultural Yield Forecasting")
st.markdown("### Predict Future Crop Yields Using Machine Learning")

# Load data
@st.cache_data
def get_forecast_data():
    return load_climate_data()

df = get_forecast_data()

if df.empty:
    st.error("⚠️ No data available")
    st.stop()

# Sidebar: Model Configuration
st.sidebar.markdown("## ⚙️ Forecasting Settings")

# Region and crop selection
if 'Country' in df.columns:
    countries = sorted(df['Country'].unique())
    selected_country = st.sidebar.selectbox("🌍 Select Country", countries)
else:
    st.error("Country column not found in dataset")
    st.stop()

if 'Crop_Type' in df.columns:
    crops = sorted(df[df['Country'] == selected_country]['Crop_Type'].unique())
    selected_crop = st.sidebar.selectbox("🌾 Select Crop", crops)
else:
    st.error("Crop_Type column not found in dataset")
    st.stop()

# Forecast horizon
forecast_years = st.sidebar.slider("🔮 Forecast Horizon (Years)", 1, 30, 10)

# Filter data
forecast_df = df[(df['Country'] == selected_country) & (df['Crop_Type'] == selected_crop)].copy()

if len(forecast_df) < 10:
    st.warning(f"⚠️ Insufficient data for {selected_country} - {selected_crop}. Need at least 10 records.")
    st.stop()

st.success(f"✅ Using {len(forecast_df)} historical records for forecasting")

# Prepare features
st.markdown("---")
st.markdown("## 🔧 Model Training")

# Feature engineering
required_cols = ['Year', 'Average_Temperature_C', 'Total_Precipitation_mm', 'Crop_Yield_MT_per_HA']
if not all(col in forecast_df.columns for col in required_cols):
    st.error("Required columns missing for forecasting")
    st.stop()

# Prepare training data
X_cols = ['Year', 'Average_Temperature_C', 'Total_Precipitation_mm']

# Add additional features if available
optional_cols = ['CO2_Emissions_MT', 'Fertilizer_Use_KG_per_HA', 'Pesticide_Use_KG_per_HA', 'Irrigation_Access_Pct']
for col in optional_cols:
    if col in forecast_df.columns:
        X_cols.append(col)

X = forecast_df[X_cols].copy()
y = forecast_df['Crop_Yield_MT_per_HA'].copy()

# Handle missing values
X = X.fillna(X.mean())
y = y.fillna(y.mean())

# Train-test split
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# Train Random Forest model
with st.spinner("🤖 Training Random Forest model..."):
    model = RandomForestRegressor(
        n_estimators=100,
        max_depth=10,
        random_state=42,
        n_jobs=-1
    )
    model.fit(X_train, y_train)
    
    # Predictions
    y_pred = model.predict(X_test)
    
    # Metrics
    mse = mean_squared_error(y_test, y_pred)
    rmse = np.sqrt(mse)
    r2 = r2_score(y_test, y_pred)

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("📊 R² Score", f"{r2:.4f}")

with col2:
    st.metric("📉 RMSE", f"{rmse:.4f}")

with col3:
    st.metric("🎯 Mean Yield", f"{y.mean():.2f} MT/HA")

# Feature importance
st.markdown("### 🔍 Feature Importance")

importance_df = pd.DataFrame({
    'Feature': X_cols,
    'Importance': model.feature_importances_
}).sort_values('Importance', ascending=False)

fig_importance = go.Figure(go.Bar(
    x=importance_df['Importance'],
    y=importance_df['Feature'],
    orientation='h',
    marker_color='#2ecc71'
))
fig_importance.update_layout(
    title='Feature Importance in Yield Prediction',
    xaxis_title='Importance',
    yaxis_title='Feature',
    height=300
)
st.plotly_chart(fig_importance, use_container_width=True)

# Future Predictions
st.markdown("---")
st.markdown("## 🔮 Future Yield Predictions")

# Generate future scenarios
last_year = forecast_df['Year'].max()
future_years = np.arange(last_year + 1, last_year + forecast_years + 1)

# Create future feature matrix
# Use trend extrapolation for climate variables
temp_trend = np.polyfit(forecast_df['Year'], forecast_df['Average_Temperature_C'], 1)
rain_trend = np.polyfit(forecast_df['Year'], forecast_df['Total_Precipitation_mm'], 1)

future_temp = temp_trend[0] * future_years + temp_trend[1]
future_rain = rain_trend[0] * future_years + rain_trend[1]

# Build future X
future_X = pd.DataFrame({
    'Year': future_years,
    'Average_Temperature_C': future_temp,
    'Total_Precipitation_mm': future_rain
})

# Add other features (keep constant or trend)
for col in X_cols:
    if col not in future_X.columns:
        if col in forecast_df.columns:
            future_X[col] = forecast_df[col].mean()

# Predict
future_yield = model.predict(future_X[X_cols])

# Calculate confidence intervals (using prediction std)
prediction_std = np.std(y_test - y_pred)
confidence_interval = 1.96 * prediction_std  # 95% CI

# Visualization with actionable insights
fig = go.Figure()

# Historical data
fig.add_trace(go.Scatter(
    x=forecast_df['Year'],
    y=forecast_df['Crop_Yield_MT_per_HA'],
    mode='lines+markers',
    name='Historical Yield',
    line=dict(color='#3498db', width=2),
    marker=dict(size=6)
))

# Future predictions
fig.add_trace(go.Scatter(
    x=future_years,
    y=future_yield,
    mode='lines+markers',
    name='Predicted Yield',
    line=dict(color='#e74c3c', width=3, dash='dash'),
    marker=dict(size=8, symbol='diamond')
))

# Confidence bands
fig.add_trace(go.Scatter(
    x=np.concatenate([future_years, future_years[::-1]]),
    y=np.concatenate([
        future_yield + confidence_interval,
        (future_yield - confidence_interval)[::-1]
    ]),
    fill='toself',
    fillcolor='rgba(231, 76, 60, 0.2)',
    line=dict(color='rgba(255,255,255,0)'),
    name='95% Confidence',
    showlegend=True
))

# Add trend indicators
historical_trend = np.polyfit(forecast_df['Year'], forecast_df['Crop_Yield_MT_per_HA'], 1)[0]
future_trend = np.polyfit(future_years, future_yield, 1)[0]

fig.update_layout(
    title=f'Yield Forecast: {selected_country} - {selected_crop}',
    xaxis_title='Year',
    yaxis_title='Yield (MT/HA)',
    hovermode='x unified',
    height=500,
    template='plotly_white'
)

st.plotly_chart(fig, use_container_width=True)

# Detailed forecast insights
st.markdown("---")
st.markdown("## 📊 Forecast Analysis & Strategic Implications")

col_insight1, col_insight2, col_insight3 = st.columns(3)

current_yield = forecast_df['Crop_Yield_MT_per_HA'].iloc[-1]
avg_future_yield = future_yield.mean()
yield_change = avg_future_yield - current_yield
yield_change_pct = (yield_change / current_yield) * 100

with col_insight1:
    st.metric(
        "📈 Current Yield (Latest Year)",
        f"{current_yield:.2f} MT/HA",
        "Baseline"
    )

with col_insight2:
    st.metric(
        "🔮 Average Forecast ({} years)".format(forecast_years),
        f"{avg_future_yield:.2f} MT/HA",
        f"{yield_change_pct:+.1f}%"
    )

with col_insight3:
    final_year_yield = future_yield[-1]
    total_change = final_year_yield - current_yield
    total_change_pct = (total_change / current_yield) * 100
    
    st.metric(
        f"📅 {int(future_years[-1])} Forecast",
        f"{final_year_yield:.2f} MT/HA",
        f"{total_change_pct:+.1f}%"
    )

# Strategic recommendations based on forecast
st.markdown("### 💡 Strategic Recommendations")

if yield_change_pct < -10:
    st.error(f"""
    🚨 **CRITICAL: Major Yield Decline Projected** ({yield_change_pct:.1f}%)
    
    **Forecast Summary:**
    - Current yield: {current_yield:.2f} MT/HA
    - Projected average: {avg_future_yield:.2f} MT/HA
    - Expected decline: {abs(yield_change):.2f} MT/HA
    
    **URGENT INTERVENTIONS REQUIRED:**
    
    1. **Immediate (0-2 years):**
       - Switch to climate-resilient crop varieties
       - Invest in irrigation infrastructure
       - Implement soil conservation measures
       - Secure crop insurance
    
    2. **Short-term (2-5 years):**
       - Diversify crop portfolio
       - Adopt precision agriculture technologies
       - Build water storage capacity
       - Train farmers on adaptive practices
    
    3. **Long-term (5-10 years):**
       - Research and develop heat/drought tolerant varieties
       - Transform to climate-smart agriculture
       - Consider crop/region shifts if necessary
    
    **Economic Impact:** Potential revenue loss of {abs(yield_change * 250):.0f} $/HA/year (assuming $250/MT).
    Without intervention, cumulative losses could exceed ${abs(yield_change * 250 * forecast_years):.0f}/HA over {forecast_years} years.
    """)

elif yield_change_pct < -5:
    st.warning(f"""
    ⚠️ **WARNING: Moderate Yield Decline Expected** ({yield_change_pct:.1f}%)
    
    **Projected Impact:**
    - Decline of {abs(yield_change):.2f} MT/HA over {forecast_years} years
    - Potential revenue impact: ${abs(yield_change * 250):.0f}/HA/year
    
    **RECOMMENDED ACTIONS:**
    
    1. **Adaptation Measures (Priority: HIGH):**
       - Implement efficient irrigation systems (drip/sprinkler)
       - Use improved seed varieties
       - Optimize fertilizer application based on soil tests
       - Monitor weather forecasts and adjust planting dates
    
    2. **Risk Management:**
       - Consider crop insurance options
       - Diversify income sources
       - Build emergency reserves
    
    3. **Capacity Building:**
       - Training on climate-smart practices
       - Access to agricultural extension services
       - Join farmer cooperatives for shared resources
    """)

elif yield_change_pct < 5:
    st.info(f"""
    ℹ️ **Stable Yields Projected** ({yield_change_pct:+.1f}%)
    
    **Outlook:** Yields expected to remain relatively stable around {avg_future_yield:.2f} MT/HA.
    
    **OPTIMIZATION STRATEGY:**
    
    1. **Maximize Current Potential:**
       - Fine-tune existing practices
       - Adopt precision agriculture for efficiency
       - Optimize input usage (water, fertilizer, pesticides)
    
    2. **Prepare for Variability:**
       - Build resilience against climate shocks
       - Maintain diverse crop portfolio
       - Keep updated on best practices
    
    3. **Continuous Improvement:**
       - Regular soil testing and amendment
       - Integrated pest management
       - Technology adoption for monitoring
    """)

else:
    st.success(f"""
    ✅ **POSITIVE: Yield Growth Projected** ({yield_change_pct:+.1f}%)
    
    **Forecast Summary:**
    - Current yield: {current_yield:.2f} MT/HA
    - Projected average: {avg_future_yield:.2f} MT/HA
    - Expected increase: {yield_change:.2f} MT/HA
    
    **GROWTH OPPORTUNITY ACTIONS:**
    
    1. **Maximize Growth Potential:**
       - Scale up successful practices
       - Invest in yield-enhancing technologies
       - Explore premium market opportunities
       - Consider expanding production area
    
    2. **Sustain Momentum:**
       - Continue innovation and experimentation
       - Share best practices with community
       - Monitor for emerging risks
       - Maintain soil health for long-term productivity
    
    3. **Economic Optimization:**
       - Potential revenue increase: ${yield_change * 250:.0f}/HA/year
       - Cumulative benefit over {forecast_years} years: ${yield_change * 250 * forecast_years:.0f}/HA
       - Consider value-added processing
       - Explore export markets
    
    **Note:** Ensure sustainable practices to maintain this positive trajectory.
    """)

# Scenario Analysis
st.markdown("---")
st.markdown("## 🌡️ Climate Scenario Analysis")

st.info("Adjust climate variables to see impact on yield predictions")

col_scenario1, col_scenario2 = st.columns(2)

with col_scenario1:
    temp_change = st.slider(
        "🌡️ Temperature Change (°C)",
        min_value=-5.0,
        max_value=5.0,
        value=0.0,
        step=0.5,
        help="Adjust average temperature for scenario analysis"
    )

with col_scenario2:
    rain_change = st.slider(
        "💧 Rainfall Change (%)",
        min_value=-50,
        max_value=50,
        value=0,
        step=5,
        help="Adjust rainfall percentage for scenario analysis"
    )

if temp_change != 0 or rain_change != 0:
    # Adjusted scenario
    scenario_X = future_X.copy()
    scenario_X['Average_Temperature_C'] += temp_change
    scenario_X['Total_Precipitation_mm'] *= (1 + rain_change/100)
    
    scenario_yield = model.predict(scenario_X[X_cols])
    
    # Comparison plot
    fig_scenario = go.Figure()
    
    fig_scenario.add_trace(go.Scatter(
        x=future_years,
        y=future_yield,
        mode='lines',
        name='Baseline Scenario',
        line=dict(color='#3498db', width=3)
    ))
    
    fig_scenario.add_trace(go.Scatter(
        x=future_years,
        y=scenario_yield,
        mode='lines',
        name='Adjusted Scenario',
        line=dict(color='#e74c3c', width=3, dash='dot')
    ))
    
    fig_scenario.update_layout(
        title='Scenario Comparison',
        xaxis_title='Year',
        yaxis_title='Yield (MT/HA)',
        height=400
    )
    
    st.plotly_chart(fig_scenario, use_container_width=True)
    
    # Impact summary
    baseline_avg = future_yield.mean()
    scenario_avg = scenario_yield.mean()
    change_pct = ((scenario_avg - baseline_avg) / baseline_avg) * 100
    
    if change_pct > 0:
        st.success(f"✅ Scenario yields {change_pct:.1f}% higher than baseline ({scenario_avg:.2f} vs {baseline_avg:.2f} MT/HA)")
    else:
        st.warning(f"⚠️ Scenario yields {abs(change_pct):.1f}% lower than baseline ({scenario_avg:.2f} vs {baseline_avg:.2f} MT/HA)")

# Save predictions
st.markdown("---")

if st.button("💾 Save Predictions to Database"):
    prediction_data = {
        'country': selected_country,
        'crop_type': selected_crop,
        'forecast_years': forecast_years.tolist(),
        'predicted_yields': future_yield.tolist(),
        'model_r2': float(r2),
        'model_rmse': float(rmse),
        'timestamp': pd.Timestamp.now().isoformat()
    }
    
    if save_prediction(prediction_data):
        st.success("✅ Predictions saved to MongoDB!")
    else:
        st.error("❌ Failed to save predictions")

# Download predictions
prediction_export = pd.DataFrame({
    'Year': future_years,
    'Predicted_Yield': future_yield,
    'Lower_CI': future_yield - confidence_interval,
    'Upper_CI': future_yield + confidence_interval
})

csv = prediction_export.to_csv(index=False)
st.download_button(
    "📥 Download Predictions",
    data=csv,
    file_name=f"yield_forecast_{selected_country}_{selected_crop}.csv",
    mime="text/csv"
)

# Footer
st.markdown("---")
st.info("🤖 **Model:** Random Forest Regressor trained on historical climate and yield data. Predictions include 95% confidence intervals.")