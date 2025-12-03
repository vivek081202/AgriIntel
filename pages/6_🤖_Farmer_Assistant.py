import streamlit as st
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))
from db_connection import load_climate_data

#st.set_page_config(page_title="Farmer Assistant", page_icon="🤖", layout="wide")

# Custom CSS
st.markdown("""
<style>
    .prediction-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 15px;
        color: white;
        text-align: center;
        margin: 1rem 0;
    }
    .risk-low {
        background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
    }
    .risk-moderate {
        background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
    }
    .risk-high {
        background: linear-gradient(135deg, #fa709a 0%, #fee140 100%);
    }
    .advice-card {
        background: #f8f9fa;
        padding: 1.5rem;
        border-radius: 10px;
        border-left: 5px solid #2ecc71;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

st.title("🤖 AI-Powered Farmer Assistant")
st.markdown("### Get Personalized Crop Yield Predictions and Adaptive Strategies")

# Load and prepare model
@st.cache_resource
def train_prediction_model():
    """Train ML model for yield prediction"""
    df = load_climate_data()
    
    if df.empty:
        return None, None
    
    # Prepare features
    feature_cols = ['Average_Temperature_C', 'Total_Rainfall_mm', 'CO2_Emissions_MT']
    
    # Add optional features if available
    optional = ['Fertilizer_Use_KG_per_HA', 'Pesticide_Use_KG_per_HA', 'Irrigation_Access_Pct']
    for col in optional:
        if col in df.columns:
            feature_cols.append(col)
    
    X = df[feature_cols].fillna(df[feature_cols].mean())
    y = df['Crop_Yield_MT_per_HA'].fillna(df['Crop_Yield_MT_per_HA'].mean())
    
    model = RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1)
    model.fit(X, y)
    
    return model, feature_cols

model, feature_cols = train_prediction_model()

if model is None:
    st.error("⚠️ Unable to load prediction model. Please ensure data is available.")
    st.stop()

st.success("✅ AI Model Loaded Successfully!")

# Input Form
st.markdown("---")
st.markdown("## 📝 Enter Your Farm Details")

col_form1, col_form2 = st.columns(2)

with col_form1:
    st.markdown("### 🌍 Location & Crop")
    
    region = st.text_input(
        "Region/Country",
        placeholder="e.g., India, United States",
        help="Enter your farming region"
    )
    
    crop_type = st.selectbox(
        "🌾 Crop Type",
        ["Wheat", "Rice", "Maize", "Soybeans", "Cotton", "Sugarcane", "Barley", "Potato"],
        help="Select the crop you're planning to grow"
    )
    
    soil_type = st.selectbox(
        "🌱 Soil Type",
        ["Loamy", "Clay", "Sandy", "Silty", "Peaty", "Chalky"],
        help="Select your soil type"
    )

with col_form2:
    st.markdown("### 🌡️ Climate Conditions")
    
    avg_temp = st.slider(
        "Average Temperature (°C)",
        min_value=-10.0,
        max_value=45.0,
        value=25.0,
        step=0.5,
        help="Average temperature during growing season"
    )
    
    avg_rainfall = st.slider(
        "Average Rainfall (mm)",
        min_value=0,
        max_value=3000,
        value=800,
        step=50,
        help="Total rainfall during growing season"
    )
    
    co2_level = st.slider(
        "CO₂ Level (MT)",
        min_value=0.0,
        max_value=100.0,
        value=5.0,
        step=0.5,
        help="Estimated CO₂ emissions in your region"
    )

# Additional inputs (if features available)
col_add1, col_add2, col_add3 = st.columns(3)

with col_add1:
    fertilizer = st.number_input(
        "Fertilizer Use (KG/HA)",
        min_value=0.0,
        max_value=500.0,
        value=100.0,
        step=10.0
    ) if 'Fertilizer_Use_KG_per_HA' in feature_cols else 0

with col_add2:
    pesticide = st.number_input(
        "Pesticide Use (KG/HA)",
        min_value=0.0,
        max_value=50.0,
        value=5.0,
        step=0.5
    ) if 'Pesticide_Use_KG_per_HA' in feature_cols else 0

with col_add3:
    irrigation = st.number_input(
        "Irrigation Access (%)",
        min_value=0.0,
        max_value=100.0,
        value=60.0,
        step=5.0
    ) if 'Irrigation_Access_Pct' in feature_cols else 0

# Predict Button
st.markdown("---")

if st.button("🔮 Predict Yield & Get Advice", type="primary", use_container_width=True):
    
    # Prepare input
    input_data = {
        'Average_Temperature_C': avg_temp,
        'Total_Rainfall_mm': avg_rainfall,
        'CO2_Emissions_MT': co2_level
    }
    
    if 'Fertilizer_Use_KG_per_HA' in feature_cols:
        input_data['Fertilizer_Use_KG_per_HA'] = fertilizer
    if 'Pesticide_Use_KG_per_HA' in feature_cols:
        input_data['Pesticide_Use_KG_per_HA'] = pesticide
    if 'Irrigation_Access_Pct' in feature_cols:
        input_data['Irrigation_Access_Pct'] = irrigation
    
    input_df = pd.DataFrame([input_data])
    
    # Make prediction
    predicted_yield = model.predict(input_df)[0]
    
    # Calculate risk category
    if predicted_yield > 5.0:
        risk_category = "Low"
        risk_class = "risk-low"
        risk_emoji = "🟢"
    elif predicted_yield > 3.0:
        risk_category = "Moderate"
        risk_class = "risk-moderate"
        risk_emoji = "🟡"
    else:
        risk_category = "High"
        risk_class = "risk-high"
        risk_emoji = "🔴"
    
    # Display Results
    st.markdown("---")
    st.markdown("## 🎯 Prediction Results")
    
    col_res1, col_res2, col_res3 = st.columns(3)
    
    with col_res1:
        st.markdown(f"""
        <div class="prediction-card">
            <h3>🌾 Expected Yield</h3>
            <h1>{predicted_yield:.2f}</h1>
            <p>MT/HA</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col_res2:
        st.markdown(f"""
        <div class="prediction-card {risk_class}">
            <h3>{risk_emoji} Risk Level</h3>
            <h1>{risk_category}</h1>
            <p>Climate Risk</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col_res3:
        revenue_estimate = predicted_yield * 250  # Assuming $250 per MT
        st.markdown(f"""
        <div class="prediction-card" style="background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);">
            <h3>💰 Est. Revenue</h3>
            <h1>${revenue_estimate:.0f}</h1>
            <p>per Hectare</p>
        </div>
        """, unsafe_allow_html=True)
    
    # Adaptive Advice
    st.markdown("---")
    st.markdown("## 💡 Personalized Recommendations")
    
    # Generate advice based on conditions
    advice_list = []
    
    # Temperature advice
    if avg_temp > 30:
        advice_list.append({
        'icon': '🌱',
        'title': f'{soil_type} Soil Management',
        'advice': soil_advice.get(soil_type, 'Conduct soil testing for specific recommendations.')
    })
    
    # Yield optimization
    if predicted_yield < 3.0:
        advice_list.append({
            'icon': '📈',
            'title': 'Yield Enhancement Strategy',
            'advice': 'Low yield predicted. Focus on: (1) Soil health improvement, (2) Optimal fertilizer application, (3) Pest management, (4) Water conservation techniques.'
        })
    
    # Display advice cards
    for advice in advice_list:
        st.markdown(f"""
        <div class="advice-card">
            <h3>{advice['icon']} {advice['title']}</h3>
            <p>{advice['advice']}</p>
        </div>
        """, unsafe_allow_html=True)
    
    # Climate Change Adaptation
    st.markdown("---")
    st.markdown("## 🌍 Climate Adaptation Strategies")
    
    col_adapt1, col_adapt2 = st.columns(2)
    
    with col_adapt1:
        st.markdown("""
        ### 🔄 Crop Rotation
        - Rotate with nitrogen-fixing legumes
        - Alternate deep and shallow-rooted crops
        - Break pest and disease cycles
        
        ### 🌾 Variety Selection
        - Choose climate-resilient varieties
        - Use locally adapted seeds
        - Consider hybrid options for better yields
        """)
    
    with col_adapt2:
        st.markdown("""
        ### 💧 Water Management
        - Install efficient irrigation systems
        - Practice deficit irrigation in dry periods
        - Harvest rainwater for supplemental use
        
        ### 🌿 Soil Conservation
        - Use cover crops to prevent erosion
        - Apply compost regularly
        - Practice minimum tillage
        """)
    
    # Export Report
    st.markdown("---")
    
    report_data = f"""
    AGRICULTURAL YIELD PREDICTION REPORT
    ====================================
    
    Farm Details:
    - Region: {region}
    - Crop Type: {crop_type}
    - Soil Type: {soil_type}
    
    Climate Conditions:
    - Average Temperature: {avg_temp}°C
    - Average Rainfall: {avg_rainfall}mm
    - CO₂ Level: {co2_level} MT
    
    Prediction Results:
    - Expected Yield: {predicted_yield:.2f} MT/HA
    - Risk Category: {risk_category}
    - Estimated Revenue: ${revenue_estimate:.0f}/HA
    
    Key Recommendations:
    """
    
    for i, advice in enumerate(advice_list, 1):
        report_data += f"\n{i}. {advice['title']}\n   {advice['advice']}\n"
    
    report_data += """
    
    Generated by AgriIntel AI Farmer Assistant
    ==========================================
    """
    
    st.download_button(
        "📄 Download Full Report",
        data=report_data,
        file_name=f"yield_prediction_{crop_type}_{region}.txt",
        mime="text/plain"
    )

# Example Scenarios
st.markdown("---")
st.markdown("## 📚 Example Scenarios")

with st.expander("🌾 View Sample Predictions"):
    examples = [
        {
            'region': 'Punjab, India',
            'crop': 'Wheat',
            'temp': 22.0,
            'rain': 650,
            'yield': 4.8,
            'risk': 'Low'
        },
        {
            'region': 'California, USA',
            'crop': 'Maize',
            'temp': 28.0,
            'rain': 550,
            'yield': 6.2,
            'risk': 'Low'
        },
        {
            'region': 'Sub-Saharan Africa',
            'crop': 'Maize',
            'temp': 32.0,
            'rain': 400,
            'yield': 2.1,
            'risk': 'High'
        }
    ]
    
    example_df = pd.DataFrame(examples)
    example_df.columns = ['Region', 'Crop', 'Temp (°C)', 'Rain (mm)', 'Yield (MT/HA)', 'Risk']
    
    st.dataframe(example_df, use_container_width=True)

# Footer
st.markdown("---")
st.info("""
🤖 **About the Assistant:**  
This AI-powered tool uses machine learning trained on global agricultural data to provide personalized yield predictions and adaptive strategies. 
Predictions are based on current climate conditions and agricultural practices.
""")

st.warning("⚠️ **Disclaimer:** Predictions are estimates based on historical data. Actual yields may vary due to unforeseen factors.")

            'icon': '🌡️',
            'title': 'High Temperature Alert',
            'advice': f'Temperature of {avg_temp}°C is above optimal. Consider heat-resistant crop varieties and increase irrigation frequency. Mulching can help reduce soil temperature.'
        })
    elif avg_temp < 15:
        advice_list.append({
            'icon': '❄️',
            'title': 'Low Temperature Warning',
            'advice': f'Temperature of {avg_temp}°C may slow growth. Use protective covers during cold nights and consider cold-tolerant varieties.'
        })
    else:
        advice_list.append({
            'icon': '✅',
            'title': 'Optimal Temperature',
            'advice': f'Temperature of {avg_temp}°C is within optimal range for {crop_type}. Maintain current practices.'
        })
    
    # Rainfall advice
    if avg_rainfall < 500:
        advice_list.append({
            'icon': '💧',
            'title': 'Water Stress Risk',
            'advice': f'Low rainfall ({avg_rainfall}mm) detected. Implement drip irrigation, rainwater harvesting, and water-efficient practices. Consider drought-resistant varieties.'
        })
    elif avg_rainfall > 1500:
        advice_list.append({
            'icon': '🌊',
            'title': 'Excess Rainfall Alert',
            'advice': f'High rainfall ({avg_rainfall}mm) may cause waterlogging. Ensure proper drainage, use raised beds, and monitor for fungal diseases.'
        })
    else:
        advice_list.append({
            'icon': '✅',
            'title': 'Adequate Rainfall',
            'advice': f'Rainfall of {avg_rainfall}mm is suitable. Supplement with irrigation during dry spells.'
        })
    
    # Soil-specific advice
    soil_advice = {
        'Loamy': 'Excellent soil! Loamy soil retains moisture well. Maintain organic matter through composting.',
        'Clay': 'Clay soil retains water but drains slowly. Add organic matter to improve structure and avoid overwatering.',
        'Sandy': 'Sandy soil drains quickly. Increase organic matter, mulch heavily, and use frequent light irrigation.',
        'Silty': 'Silty soil is fertile but erodes easily. Use cover crops and avoid over-cultivation.',
        'Peaty': 'Peaty soil is acidic. Add lime if needed and ensure good drainage.',
        'Chalky': 'Chalky soil is alkaline. Add organic matter and consider pH-tolerant crop varieties.'
    }
    
    advice_list.append({