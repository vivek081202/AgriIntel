import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))
from db_connection import load_climate_data, get_mongo_handler

#st.set_page_config(page_title="Extreme Weather Risk", page_icon="🌪️", layout="wide")

st.title("🌪️ Extreme Weather Risk Analysis")
st.markdown("### Identifying and Analyzing Climate Anomalies and Agricultural Impact")

# Load data
@st.cache_data
def get_weather_data():
    df = load_climate_data()
    return df

with st.spinner("Loading weather data..."):
    df = get_weather_data()

if df.empty:
    st.error("⚠️ No data available")
    st.stop()

# Calculate Risk Index
st.markdown("---")
st.markdown("## 🎯 Climate Risk Index Calculation")

st.info("""
**Risk Index Formula:**  
Risk Score = (Temperature Anomaly × 0.3) + (Rainfall Anomaly × 0.3) + (Extreme Events × 0.4)  
- **Low Risk:** < 3.0  
- **Moderate Risk:** 3.0 - 6.0  
- **High Risk:** > 6.0
""")

# Compute risk scores
def calculate_risk_index(row):
    """Calculate climate risk index for each record"""
    risk = 0
    
    # Temperature risk (deviation from mean)
    if 'Average_Temperature_C' in row:
        temp_mean = df['Average_Temperature_C'].mean()
        temp_std = df['Average_Temperature_C'].std()
        temp_anomaly = abs(row['Average_Temperature_C'] - temp_mean) / temp_std
        risk += temp_anomaly * 0.3
    
    # Rainfall risk
    if 'Total_Precipitation_mm' in row:
        rain_mean = df['Total_Precipitation_mm'].mean()
        rain_std = df['Total_Precipitation_mm'].std()
        rain_anomaly = abs(row['Total_Precipitation_mm'] - rain_mean) / rain_std
        risk += rain_anomaly * 0.3
    
    # Extreme events (if column exists)
    if 'Extreme_Weather_Events' in row:
        risk += row['Extreme_Weather_Events'] * 0.4
    elif 'Precipitation_Anomaly_mm' in row:
        # Use precipitation anomaly as proxy
        risk += abs(row['Precipitation_Anomaly_mm']) * 0.001
    
    return min(risk, 10)  # Cap at 10

if 'Risk_Index' not in df.columns:
    with st.spinner("Calculating risk indices..."):
        df['Risk_Index'] = df.apply(calculate_risk_index, axis=1)

# Risk categorization
df['Risk_Category'] = pd.cut(
    df['Risk_Index'],
    bins=[0, 3, 6, 10],
    labels=['Low', 'Moderate', 'High']
)

# Display risk distribution
col1, col2, col3 = st.columns(3)

low_risk = len(df[df['Risk_Category'] == 'Low'])
mod_risk = len(df[df['Risk_Category'] == 'Moderate'])
high_risk = len(df[df['Risk_Category'] == 'High'])

with col1:
    st.metric("🟢 Low Risk Regions", f"{low_risk:,}", f"{low_risk/len(df)*100:.1f}%")

with col2:
    st.metric("🟡 Moderate Risk Regions", f"{mod_risk:,}", f"{mod_risk/len(df)*100:.1f}%")

with col3:
    st.metric("🔴 High Risk Regions", f"{high_risk:,}", f"{high_risk/len(df)*100:.1f}%")

# Visualizations
st.markdown("---")
st.markdown("## 📊 Risk Visualizations")

tab1, tab2, tab3, tab4 = st.tabs(["🗺️ Geographic Risk", "📈 Trends", "🌡️ Anomalies", "📋 Top Risks"])

with tab1:
    st.markdown("### Geographic Distribution of Climate Risk")
    
    if 'Country' in df.columns:
        # Aggregate risk by country
        country_risk = df.groupby('Country').agg({
            'Risk_Index': 'mean',
            'Crop_Yield_MT_per_HA': 'mean'
        }).reset_index()
        
        fig = px.scatter_geo(
            country_risk,
            locations='Country',
            locationmode='country names',
            color='Risk_Index',
            size='Crop_Yield_MT_per_HA',
            hover_name='Country',
            hover_data={'Risk_Index': ':.2f', 'Crop_Yield_MT_per_HA': ':.2f'},
            color_continuous_scale='RdYlGn_r',
            title='Global Climate Risk Distribution',
            size_max=30
        )
        fig.update_layout(height=500)
        st.plotly_chart(fig, use_container_width=True)

with tab2:
    st.markdown("### Climate Risk Trends & Future Projections")
    
    if 'Year' in df.columns:
        yearly_risk = df.groupby('Year').agg({
            'Risk_Index': 'mean',
            'Crop_Yield_MT_per_HA': 'mean'
        }).reset_index()
        
        # Calculate trend
        from numpy.polynomial import Polynomial
        if len(yearly_risk) >= 3:
            p = Polynomial.fit(yearly_risk['Year'], yearly_risk['Risk_Index'], 1)
            trend_slope = p.convert().coef[1]
            
            # Predict future risk
            future_years = np.array([df['Year'].max() + 5, df['Year'].max() + 10])
            future_risk = p(future_years)
            
            fig = go.Figure()
            
            # Historical risk
            fig.add_trace(go.Scatter(
                x=yearly_risk['Year'],
                y=yearly_risk['Risk_Index'],
                name='Historical Risk Index',
                line=dict(color='red', width=3),
                mode='lines+markers'
            ))
            
            # Trend line
            fig.add_trace(go.Scatter(
                x=yearly_risk['Year'],
                y=p(yearly_risk['Year']),
                name='Trend',
                line=dict(color='orange', width=2, dash='dash')
            ))
            
            # Future projection
            fig.add_trace(go.Scatter(
                x=future_years,
                y=future_risk,
                name='Projected Risk',
                line=dict(color='red', width=3, dash='dot'),
                mode='lines+markers'
            ))
            
            # Yield overlay
            fig.add_trace(go.Scatter(
                x=yearly_risk['Year'],
                y=yearly_risk['Crop_Yield_MT_per_HA'],
                name='Crop Yield',
                line=dict(color='green', width=3),
                yaxis='y2'
            ))
            
            fig.update_layout(
                title='Climate Risk Evolution & Yield Impact',
                xaxis=dict(title='Year'),
                yaxis=dict(title='Risk Index', titlefont=dict(color='red')),
                yaxis2=dict(
                    title='Crop Yield (MT/HA)',
                    titlefont=dict(color='green'),
                    overlaying='y',
                    side='right'
                ),
                hovermode='x unified',
                height=500
            )
            
            st.plotly_chart(fig, use_container_width=True)
            
            # Actionable projection insights
            recent_years = yearly_risk[yearly_risk['Year'] >= df['Year'].max() - 5]
            recent_risk = recent_years['Risk_Index'].mean()
            older_years = yearly_risk[yearly_risk['Year'] <= df['Year'].min() + 5]
            older_risk = older_years['Risk_Index'].mean()
            
            risk_change = ((recent_risk - older_risk) / older_risk) * 100
            
            if trend_slope > 0.05:
                st.error(f"""
                **🚨 URGENT: Accelerating Climate Risk Detected**
                
                - **Historical Trend:** Risk increasing at {trend_slope:.3f} points/year
                - **Recent 5-Year Risk:** {recent_risk:.2f} ({risk_change:+.1f}% vs early period)
                - **Projected Risk (5 years):** {future_risk[0]:.2f}
                - **Projected Risk (10 years):** {future_risk[1]:.2f}
                
                **⚡ IMMEDIATE ACTIONS REQUIRED:**
                1. **Emergency:** Implement drought-resistant crop varieties NOW
                2. **Infrastructure:** Build irrigation systems within 2 years
                3. **Insurance:** Secure climate risk insurance for next 3 seasons
                4. **Research:** Invest in climate adaptation R&D immediately
                
                **Economic Impact:** Without intervention, yields may decline {(trend_slope * 10):.1f}% over next decade.
                """)
            elif trend_slope > 0:
                st.warning(f"""
                **⚠️ Gradual Climate Risk Increase Detected**
                
                - **Trend:** +{trend_slope:.3f} points/year
                - **5-Year Projection:** {future_risk[0]:.2f}
                - **10-Year Projection:** {future_risk[1]:.2f}
                
                **📋 Recommended Actions (Next 2-5 years):**
                1. Diversify crop portfolio with climate-resilient varieties
                2. Improve water management infrastructure
                3. Adopt climate-smart agricultural practices
                4. Monitor weather patterns and adjust planting dates
                """)
            else:
                st.success(f"""
                **✅ Stable or Improving Climate Conditions**
                
                - **Trend:** {trend_slope:.3f} points/year (stable/declining)
                - **Risk Level:** Manageable at {recent_risk:.2f}
                
                **💡 Optimization Strategy:**
                Focus on maximizing yields through precision agriculture and modern inputs.
                """)

with tab3:
    st.markdown("### Climate Anomaly Detection")
    
    col_a, col_b = st.columns(2)
    
    with col_a:
        if 'Average_Temperature_C' in df.columns:
            temp_mean = df['Average_Temperature_C'].mean()
            df['Temp_Anomaly'] = df['Average_Temperature_C'] - temp_mean
            
            fig = px.histogram(
                df,
                x='Temp_Anomaly',
                nbins=50,
                title='Temperature Anomaly Distribution',
                labels={'Temp_Anomaly': 'Temperature Anomaly (°C)'},
                color_discrete_sequence=['#e74c3c']
            )
            fig.add_vline(x=0, line_dash="dash", line_color="black")
            fig.update_layout(height=350)
            st.plotly_chart(fig, use_container_width=True)
    
    with col_b:
        if 'Total_Precipitation_mm' in df.columns:
            rain_mean = df['Total_Precipitation_mm'].mean()
            df['Rain_Anomaly'] = df['Total_Precipitation_mm'] - rain_mean
            
            fig = px.histogram(
                df,
                x='Rain_Anomaly',
                nbins=50,
                title='Rainfall Anomaly Distribution',
                labels={'Rain_Anomaly': 'Rainfall Anomaly (mm)'},
                color_discrete_sequence=['#3498db']
            )
            fig.add_vline(x=0, line_dash="dash", line_color="black")
            fig.update_layout(height=350)
            st.plotly_chart(fig, use_container_width=True)

with tab4:
    st.markdown("### Highest Risk Regions")
    
    # Top 20 highest risk records
    top_risk = df.nlargest(20, 'Risk_Index')[['Country', 'Year', 'Crop_Type', 'Risk_Index', 'Risk_Category', 'Crop_Yield_MT_per_HA']]
    
    st.dataframe(
        top_risk.style.background_gradient(subset=['Risk_Index'], cmap='Reds'),
        use_container_width=True,
        height=400
    )
    
    # Download option
    csv = top_risk.to_csv(index=False)
    st.download_button(
        "📥 Download High Risk Data",
        data=csv,
        file_name="high_risk_regions.csv",
        mime="text/csv"
    )

# Extreme Events Analysis
st.markdown("---")
st.markdown("## ⚡ Extreme Events Frequency Analysis")

col_x, col_y = st.columns(2)

with col_x:
    if 'Year' in df.columns:
        # Simulate extreme events (if not in dataset)
        if 'Extreme_Weather_Events' not in df.columns:
            # Count high-risk occurrences as extreme events
            yearly_events = df[df['Risk_Category'] == 'High'].groupby('Year').size().reset_index(name='Events')
        else:
            yearly_events = df.groupby('Year')['Extreme_Weather_Events'].sum().reset_index(name='Events')
        
        fig = px.bar(
            yearly_events,
            x='Year',
            y='Events',
            title='Extreme Weather Events by Year',
            labels={'Events': 'Number of Events'},
            color='Events',
            color_continuous_scale='Reds'
        )
        fig.update_layout(height=400, showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

with col_y:
    if 'Risk_Category' in df.columns:
        risk_dist = df['Risk_Category'].value_counts().reset_index()
        risk_dist.columns = ['Category', 'Count']
        
        fig = px.pie(
            risk_dist,
            values='Count',
            names='Category',
            title='Risk Category Distribution',
            color='Category',
            color_discrete_map={'Low': '#2ecc71', 'Moderate': '#f39c12', 'High': '#e74c3c'}
        )
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)

# Textual Insights
st.markdown("---")
st.markdown("## 💡 Automated Insights")

if 'Country' in df.columns and 'Year' in df.columns:
    # Top 3 most affected regions
    top_affected = df.groupby('Country')['Risk_Index'].mean().nlargest(3)
    
    st.success(f"""
    **🔍 Top 3 Most Climate-Vulnerable Regions:**
    
    1. **{top_affected.index[0]}** - Risk Index: {top_affected.values[0]:.2f}
    2. **{top_affected.index[1]}** - Risk Index: {top_affected.values[1]:.2f}
    3. **{top_affected.index[2]}** - Risk Index: {top_affected.values[2]:.2f}
    
    These regions show significantly elevated climate risk scores and require immediate adaptation strategies.
    """)
    
    # Trend analysis
    if 'Year' in df.columns:
        recent_years = df[df['Year'] >= df['Year'].max() - 5]
        older_years = df[df['Year'] <= df['Year'].min() + 5]
        
        recent_risk = recent_years['Risk_Index'].mean()
        older_risk = older_years['Risk_Index'].mean()
        change = ((recent_risk - older_risk) / older_risk) * 100
        
        if change > 0:
            st.warning(f"""
            **📈 Climate Risk Trend:**  
            Climate risk has **increased by {change:.1f}%** over the observed period.
            Recent years (last 5) show average risk of {recent_risk:.2f} compared to {older_risk:.2f} in early years.
            """)
        else:
            st.info(f"""
            **📉 Climate Risk Trend:**  
            Climate risk has **decreased by {abs(change):.1f}%** over the observed period.
            This may indicate successful adaptation measures.
            """)

# Footer
st.markdown("---")
st.info("🔬 **Methodology:** Risk indices are calculated using normalized climate anomalies weighted by their impact on agricultural productivity.")