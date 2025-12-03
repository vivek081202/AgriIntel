import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from scipy.stats import pearsonr, spearmanr
import seaborn as sns
import matplotlib.pyplot as plt
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))
from db_connection import load_climate_data

#st.set_page_config(page_title="Correlation Lab", page_icon="🔬", layout="wide")

st.title("🔬 Correlation Research Laboratory")
st.markdown("### Statistical Analysis of Climate-Agriculture Relationships")

# Load data
@st.cache_data
def get_correlation_data():
    return load_climate_data()

df = get_correlation_data()

if df.empty:
    st.error("⚠️ No data available")
    st.stop()

# Select numeric columns only
numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()

if len(numeric_cols) < 2:
    st.error("Insufficient numeric columns for correlation analysis")
    st.stop()

st.success(f"✅ Loaded {len(df):,} records with {len(numeric_cols)} numeric variables")

# Sidebar configuration
st.sidebar.markdown("## ⚙️ Analysis Settings")

analysis_type = st.sidebar.radio(
    "Analysis Type",
    ["Pairwise Correlation", "Correlation Matrix", "Multiple Variables"]
)

correlation_method = st.sidebar.selectbox(
    "Correlation Method",
    ["Pearson", "Spearman"],
    help="Pearson for linear relationships, Spearman for monotonic relationships"
)

# Main content based on analysis type
if analysis_type == "Pairwise Correlation":
    st.markdown("## 📊 Pairwise Variable Analysis")
    
    col_config1, col_config2 = st.columns(2)
    
    with col_config1:
        var1 = st.selectbox(
            "🔵 Select Variable 1 (X-axis)",
            numeric_cols,
            index=numeric_cols.index('Average_Temperature_C') if 'Average_Temperature_C' in numeric_cols else 0
        )
    
    with col_config2:
        var2 = st.selectbox(
            "🔴 Select Variable 2 (Y-axis)",
            numeric_cols,
            index=numeric_cols.index('Crop_Yield_MT_per_HA') if 'Crop_Yield_MT_per_HA' in numeric_cols else 1
        )
    
    if var1 == var2:
        st.warning("⚠️ Please select two different variables")
        st.stop()
    
    # Remove missing values for selected variables
    analysis_df = df[[var1, var2]].dropna()
    
    if len(analysis_df) < 3:
        st.error("Insufficient data points for correlation analysis")
        st.stop()
    
    # Calculate correlation
    if correlation_method == "Pearson":
        corr_coef, p_value = pearsonr(analysis_df[var1], analysis_df[var2])
    else:
        corr_coef, p_value = spearmanr(analysis_df[var1], analysis_df[var2])
    
    # Display metrics
    st.markdown("---")
    st.markdown("### 📈 Correlation Results")
    
    col_metric1, col_metric2, col_metric3 = st.columns(3)
    
    with col_metric1:
        st.metric(
            f"{correlation_method} Correlation",
            f"{corr_coef:.4f}",
            help="Range: -1 (perfect negative) to +1 (perfect positive)"
        )
    
    with col_metric2:
        st.metric(
            "P-value",
            f"{p_value:.6f}",
            help="Statistical significance (< 0.05 is significant)"
        )
    
    with col_metric3:
        significance = "✅ Significant" if p_value < 0.05 else "❌ Not Significant"
        st.metric("Significance", significance)
    
    # Interpretation with practical recommendations
    st.markdown("### 💡 Interpretation & Actionable Insights")
    
    # Strength interpretation
    abs_corr = abs(corr_coef)
    if abs_corr > 0.7:
        strength = "**Strong**"
        color = "green"
        action_level = "HIGH PRIORITY"
    elif abs_corr > 0.4:
        strength = "**Moderate**"
        color = "orange"
        action_level = "MEDIUM PRIORITY"
    else:
        strength = "**Weak**"
        color = "red"
        action_level = "LOW PRIORITY"
    
    # Direction interpretation
    direction = "**Positive**" if corr_coef > 0 else "**Negative**"
    
    st.markdown(f"""
    <div style="background: #f8f9fa; padding: 1.5rem; border-radius: 10px; border-left: 5px solid {color};">
        <p style="font-size: 1.1rem;">
            The relationship between <strong>{var1}</strong> and <strong>{var2}</strong> shows a 
            {strength} {direction} correlation (r = {corr_coef:.4f}).
        </p>
        <p>
            {'✅ This result is statistically significant (p < 0.05).' if p_value < 0.05 else '⚠️ This result is not statistically significant (p ≥ 0.05).'}
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown(f"**Action Priority: {action_level}**")
    
    # Practical recommendations based on specific variable combinations
    if var1 in ['Average_Temperature_C', 'Total_Precipitation_mm'] and var2 == 'Crop_Yield_MT_per_HA':
        if abs_corr > 0.4:
            if var1 == 'Average_Temperature_C':
                if corr_coef > 0:
                    st.success(f"""
                    **🌡️ Temperature Management Strategy:**
                    
                    Positive correlation ({corr_coef:.3f}) indicates yield improves with temperature in this range.
                    
                    **Actionable Steps:**
                    1. **Planting Schedule:** Time planting to maximize exposure to optimal temperatures
                    2. **Variety Selection:** Choose varieties that thrive in current temperature range
                    3. **Climate Monitoring:** As temperatures rise, be prepared to shift to heat-tolerant varieties
                    4. **Risk:** Monitor for heat stress beyond optimal range (typically >35°C for most crops)
                    
                    **Economic Impact:** Each 1°C increase correlates with {corr_coef * df[var2].std():.2f} MT/HA yield change.
                    At $250/MT, this equals ${corr_coef * df[var2].std() * 250:.0f}/HA per degree.
                    """)
                else:
                    st.warning(f"""
                    **🌡️ Heat Stress Alert:**
                    
                    Negative correlation ({corr_coef:.3f}) suggests temperature is limiting yield.
                    
                    **URGENT Actions:**
                    1. **Immediate:** Switch to heat-resistant varieties (target: within 1 season)
                    2. **Irrigation:** Implement cooling irrigation during heat waves
                    3. **Shade Management:** Consider intercropping or shade structures
                    4. **Timing:** Shift planting dates to avoid peak heat periods
                    5. **Mulching:** Apply mulch to reduce soil temperature
                    
                    **Economic Risk:** Each 1°C increase costs ~${abs(corr_coef * df[var2].std() * 250):.0f}/HA in lost yield.
                    Climate warming by 2°C could reduce revenues by ${abs(corr_coef * df[var2].std() * 250 * 2):.0f}/HA.
                    """)
            
            elif var1 == 'Total_Precipitation_mm':
                if corr_coef > 0:
                    st.success(f"""
                    **💧 Water Optimization Strategy:**
                    
                    Positive correlation ({corr_coef:.3f}) indicates yield improves with rainfall.
                    
                    **Actionable Steps:**
                    1. **Irrigation Investment:** ROI is high - each 100mm water ≈ {corr_coef * df[var2].std() * 0.1:.2f} MT/HA
                    2. **Water Harvesting:** Capture rainfall for supplemental irrigation
                    3. **Moisture Retention:** Use mulching and conservation tillage
                    4. **Drought Prep:** Build resilience with efficient irrigation systems
                    
                    **Investment Priority:** HIGH - Water management directly impacts profitability
                    Potential yield gain with optimal irrigation: {corr_coef * 100 * df[var2].std() / df[var1].std():.2f} MT/HA
                    """)
                else:
                    st.warning(f"""
                    **💧 Excess Water Management:**
                    
                    Negative correlation ({corr_coef:.3f}) suggests waterlogging or runoff issues.
                    
                    **Critical Actions:**
                    1. **Drainage Systems:** Install tile drainage or open ditches (Priority: URGENT)
                    2. **Raised Beds:** Construct raised beds in flood-prone areas
                    3. **Variety Selection:** Choose flood-tolerant varieties
                    4. **Timing:** Avoid planting in wet seasons
                    5. **Soil Management:** Improve soil structure for better drainage
                    
                    **Economic Impact:** Excess 100mm rainfall costs ~${abs(corr_coef * df[var2].std() * 0.1 * 250):.0f}/HA in yield loss.
                    """)
        else:
            st.info(f"""
            **Weak Correlation Detected ({corr_coef:.3f})**
            
            **Interpretation:** {var1} is not a major driver of {var2} in this dataset.
            
            **Recommendations:**
            1. Focus on other limiting factors (soil quality, pests, genetics)
            2. Consider interaction effects - {var1} may matter only in certain conditions
            3. Collect more data to identify true drivers of yield variability
            4. Investigate farm management practices and input quality
            """)
    
    # Generic recommendations for other variable pairs
    else:
        if abs_corr > 0.5:
            st.info(f"""
            **Strong Relationship Identified**
            
            **What this means:** Changes in {var1} are {direction.lower()} associated with changes in {var2}.
            
            **Next Steps:**
            1. Investigate causal mechanisms (does one cause the other?)
            2. Consider this relationship in planning and decision-making
            3. Monitor both variables together for early warning signs
            4. Conduct controlled experiments to confirm causality
            """)
    
    # Statistical power and sample size note
    st.markdown("---")
    st.info(f"""
    **📊 Statistical Note:**
    - Sample size: {len(analysis_df):,} observations
    - Degrees of freedom: {len(analysis_df) - 2}
    - Statistical power: {"High" if len(analysis_df) > 100 else "Moderate" if len(analysis_df) > 30 else "Low"}
    - {'Strong statistical significance' if p_value < 0.01 else 'Moderate significance' if p_value < 0.05 else 'Not significant'}
    """)
    
    # Visualization
    st.markdown("---")
    st.markdown("### 📊 Scatter Plot with Trendline")
    
    # Sample data if too large
    plot_df = analysis_df.sample(min(2000, len(analysis_df)))
    
    fig = px.scatter(
        plot_df,
        x=var1,
        y=var2,
        trendline="ols",
        title=f"{var1} vs {var2}",
        labels={var1: var1, var2: var2},
        opacity=0.6
    )
    
    # Add correlation annotation
    fig.add_annotation(
        text=f"{correlation_method} r = {corr_coef:.4f}<br>p-value = {p_value:.6f}",
        xref="paper", yref="paper",
        x=0.05, y=0.95,
        showarrow=False,
        bgcolor="white",
        bordercolor="black",
        borderwidth=1
    )
    
    fig.update_layout(height=500)
    st.plotly_chart(fig, use_container_width=True)
    
    # Distribution plots
    col_dist1, col_dist2 = st.columns(2)
    
    with col_dist1:
        fig_hist1 = px.histogram(
            analysis_df,
            x=var1,
            nbins=50,
            title=f"Distribution of {var1}",
            labels={var1: var1}
        )
        fig_hist1.update_layout(height=300)
        st.plotly_chart(fig_hist1, use_container_width=True)
    
    with col_dist2:
        fig_hist2 = px.histogram(
            analysis_df,
            x=var2,
            nbins=50,
            title=f"Distribution of {var2}",
            labels={var2: var2}
        )
        fig_hist2.update_layout(height=300)
        st.plotly_chart(fig_hist2, use_container_width=True)

elif analysis_type == "Correlation Matrix":
    st.markdown("## 🗺️ Full Correlation Matrix")
    
    # Variable selection
    selected_vars = st.multiselect(
        "Select variables to include in matrix (leave empty for all)",
        numeric_cols,
        default=None
    )
    
    if selected_vars:
        matrix_df = df[selected_vars].dropna()
    else:
        matrix_df = df[numeric_cols].dropna()
    
    if len(matrix_df) < 3:
        st.error("Insufficient data for matrix calculation")
        st.stop()
    
    # Calculate correlation matrix
    if correlation_method == "Pearson":
        corr_matrix = matrix_df.corr(method='pearson')
    else:
        corr_matrix = matrix_df.corr(method='spearman')
    
    # Heatmap visualization
    st.markdown("### 🎨 Correlation Heatmap")
    
    fig = go.Figure(data=go.Heatmap(
        z=corr_matrix.values,
        x=corr_matrix.columns,
        y=corr_matrix.columns,
        colorscale='RdBu',
        zmid=0,
        text=corr_matrix.values,
        texttemplate='%{text:.2f}',
        textfont={"size": 10},
        colorbar=dict(title="Correlation")
    ))
    
    fig.update_layout(
        title=f"{correlation_method} Correlation Matrix",
        xaxis_title="Variables",
        yaxis_title="Variables",
        height=max(500, len(corr_matrix) * 40),
        xaxis={'tickangle': -45}
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Top correlations
    st.markdown("---")
    st.markdown("### 🔝 Strongest Correlations")
    
    # Get upper triangle of correlation matrix
    mask = np.triu(np.ones_like(corr_matrix, dtype=bool), k=1)
    upper_tri = corr_matrix.where(mask)
    
    # Find top correlations
    correlations = []
    for col in upper_tri.columns:
        for idx in upper_tri.index:
            val = upper_tri.loc[idx, col]
            if not np.isnan(val):
                correlations.append({
                    'Variable 1': idx,
                    'Variable 2': col,
                    'Correlation': val,
                    'Abs_Correlation': abs(val)
                })
    
    top_corr_df = pd.DataFrame(correlations).sort_values('Abs_Correlation', ascending=False).head(10)
    top_corr_df = top_corr_df[['Variable 1', 'Variable 2', 'Correlation']]
    
    st.dataframe(
        top_corr_df.style.background_gradient(subset=['Correlation'], cmap='RdYlGn', vmin=-1, vmax=1),
        use_container_width=True
    )
    
    # Download matrix
    csv = corr_matrix.to_csv()
    st.download_button(
        "📥 Download Correlation Matrix",
        data=csv,
        file_name="correlation_matrix.csv",
        mime="text/csv"
    )

else:  # Multiple Variables
    st.markdown("## 📈 Multiple Variable Analysis")
    
    # Select target variable
    target_var = st.selectbox(
        "🎯 Select Target Variable",
        numeric_cols,
        index=numeric_cols.index('Crop_Yield_MT_per_HA') if 'Crop_Yield_MT_per_HA' in numeric_cols else 0
    )
    
    # Select predictor variables
    predictor_vars = st.multiselect(
        "📊 Select Predictor Variables (up to 6)",
        [col for col in numeric_cols if col != target_var],
        default=[col for col in ['Average_Temperature_C', 'Total_Precipitation_mm', 'CO2_Emissions_MT'] if col in numeric_cols and col != target_var][:3],
        max_selections=6
    )
    
    if not predictor_vars:
        st.warning("⚠️ Please select at least one predictor variable")
        st.stop()
    
    # Calculate correlations
    correlations = {}
    for pred in predictor_vars:
        analysis_df = df[[target_var, pred]].dropna()
        if len(analysis_df) >= 3:
            if correlation_method == "Pearson":
                corr, p_val = pearsonr(analysis_df[target_var], analysis_df[pred])
            else:
                corr, p_val = spearmanr(analysis_df[target_var], analysis_df[pred])
            correlations[pred] = {'correlation': corr, 'p_value': p_val}
    
    # Visualize correlations
    st.markdown("### 📊 Correlation Comparison")
    
    corr_df = pd.DataFrame(correlations).T
    corr_df = corr_df.sort_values('correlation', key=abs, ascending=False)
    
    fig = go.Figure(go.Bar(
        x=corr_df['correlation'],
        y=corr_df.index,
        orientation='h',
        marker_color=['green' if x > 0 else 'red' for x in corr_df['correlation']],
        text=corr_df['correlation'].apply(lambda x: f'{x:.3f}'),
        textposition='auto'
    ))
    
    fig.update_layout(
        title=f"Correlation with {target_var}",
        xaxis_title="Correlation Coefficient",
        yaxis_title="Predictor Variables",
        height=max(300, len(predictor_vars) * 60),
        xaxis_range=[-1, 1]
    )
    
    fig.add_vline(x=0, line_dash="dash", line_color="black")
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Detailed table
    st.markdown("### 📋 Detailed Results")
    
    display_df = corr_df.copy()
    display_df['Significance'] = display_df['p_value'].apply(lambda x: '✅ Significant' if x < 0.05 else '❌ Not Significant')
    display_df.columns = ['Correlation', 'P-value', 'Significance']
    
    st.dataframe(
        display_df.style.background_gradient(subset=['Correlation'], cmap='RdYlGn', vmin=-1, vmax=1),
        use_container_width=True
    )

# Footer
st.markdown("---")
st.info("""
📚 **Correlation Guide:**
- **r > 0.7**: Strong correlation
- **0.4 < r < 0.7**: Moderate correlation  
- **r < 0.4**: Weak correlation
- **p < 0.05**: Statistically significant
- **Positive r**: Variables move together
- **Negative r**: Variables move in opposite directions
""")