import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))
from db_connection import get_mongo_handler, load_climate_data

# Custom CSS
st.markdown("""
<style>
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1.5rem;
        border-radius: 10px;
        color: white;
        text-align: center;
    }
    .filter-section {
        background: #f8f9fa;
        padding: 1.5rem;
        border-radius: 10px;
        margin-bottom: 1rem;
    }
</style>
""", unsafe_allow_html=True)

st.title("📊 Exploratory Data Analysis")
st.markdown("### Comprehensive Climate-Agriculture Data Exploration")

# Load data using MongoDB queries
@st.cache_data
def get_data():
    """Load and cache data from MongoDB using aggregation"""
    handler = get_mongo_handler()
    # Use MongoDB aggregation for efficient data retrieval
    pipeline = [
        {'$sample': {'size': 10000}},  # Random sample for performance
        {
            '$project': {
                '_id': 0,
                'Country': 1,
                'Year': 1,
                'Crop_Type': 1,
                'Crop_Yield_MT_per_HA': 1,
                'Average_Temperature_C': 1,
                'Total_Precipitation_mm': 1,
                'CO2_Emissions_MT': 1,
                'Fertilizer_Use_KG_per_HA': 1,
                'Pesticide_Use_KG_per_HA': 1,
                'Irrigation_Access_Pct': 1
            }
        }
    ]
    results = handler.aggregate('climate_agriculture_data', pipeline)
    df = pd.DataFrame(results)
    return df

with st.spinner("Loading data from MongoDB..."):
    df = get_data()

if df.empty:
    st.error("⚠️ No data available. Please upload data through Admin Panel.")
    st.stop()

st.success(f"✅ Loaded {len(df):,} records from database using MongoDB aggregation")

# Sidebar Filters
st.sidebar.markdown("## 🎛️ Data Filters")

# Country filter
countries = ['All'] + sorted(df['Country'].unique().tolist()) if 'Country' in df.columns else ['All']
selected_country = st.sidebar.selectbox("🌍 Select Country", countries)

# Crop filter
crops = ['All'] + sorted(df['Crop_Type'].unique().tolist()) if 'Crop_Type' in df.columns else ['All']
selected_crop = st.sidebar.selectbox("🌾 Select Crop", crops)

# Year range filter
if 'Year' in df.columns:
    min_year, max_year = int(df['Year'].min()), int(df['Year'].max())
    year_range = st.sidebar.slider(
        "📅 Year Range",
        min_value=min_year,
        max_value=max_year,
        value=(min_year, max_year)
    )
else:
    year_range = (2000, 2024)

# Apply filters using MongoDB queries
handler = get_mongo_handler()

# Build MongoDB query
mongo_query = {}

if selected_country != 'All':
    mongo_query['Country'] = selected_country

if selected_crop != 'All':
    mongo_query['Crop_Type'] = selected_crop

if 'Year' in df.columns:
    mongo_query['Year'] = {'$gte': year_range[0], '$lte': year_range[1]}

# Use MongoDB aggregation for filtered statistics
if mongo_query:
    from db_connection import get_filtered_statistics
    filtered_stats = get_filtered_statistics(mongo_query)
    
    avg_yield = filtered_stats.get('avg_yield', 0)
    avg_temp = filtered_stats.get('avg_temp', 0)
    avg_rainfall = filtered_stats.get('avg_rainfall', 0)
    avg_co2 = filtered_stats.get('avg_co2', 0)
    record_count = filtered_stats.get('count', 0)
else:
    # Calculate from loaded data
    avg_yield = df['Crop_Yield_MT_per_HA'].mean() if 'Crop_Yield_MT_per_HA' in df.columns else 0
    avg_temp = df['Average_Temperature_C'].mean() if 'Average_Temperature_C' in df.columns else 0
    avg_rainfall = df['Total_Precipitation_mm'].mean() if 'Total_Precipitation_mm' in df.columns else 0
    avg_co2 = df['CO2_Emissions_MT'].mean() if 'CO2_Emissions_MT' in df.columns else 0
    record_count = len(df)

# Apply filters to DataFrame for visualization (after MongoDB query)
filtered_df = df.copy()
if selected_country != 'All' and 'Country' in filtered_df.columns:
    filtered_df = filtered_df[filtered_df['Country'] == selected_country]
if selected_crop != 'All' and 'Crop_Type' in filtered_df.columns:
    filtered_df = filtered_df[filtered_df['Crop_Type'] == selected_crop]
if 'Year' in filtered_df.columns:
    filtered_df = filtered_df[(filtered_df['Year'] >= year_range[0]) & (filtered_df['Year'] <= year_range[1])]

st.markdown(f"**Filtered Records:** {record_count:,} (via MongoDB query)")

# Key Metrics
st.markdown("---")
st.markdown("## 📈 Key Performance Indicators")

col1, col2, col3, col4 = st.columns(4)

with col1:
    avg_yield = filtered_df['Crop_Yield_MT_per_HA'].mean() if 'Crop_Yield_MT_per_HA' in filtered_df.columns else 0
    st.markdown(f"""
    <div class="metric-card">
        <h4>🌾 Avg Yield</h4>
        <h2>{avg_yield:.2f}</h2>
        <p>MT/HA</p>
    </div>
    """, unsafe_allow_html=True)

with col2:
    avg_temp = filtered_df['Average_Temperature_C'].mean() if 'Average_Temperature_C' in filtered_df.columns else 0
    st.markdown(f"""
    <div class="metric-card" style="background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);">
        <h4>🌡️ Avg Temperature</h4>
        <h2>{avg_temp:.1f}°C</h2>
        <p>Celsius</p>
    </div>
    """, unsafe_allow_html=True)

with col3:
    avg_rainfall = filtered_df['Total_Precipitation_mm'].mean() if 'Total_Precipitation_mm' in filtered_df.columns else 0
    st.markdown(f"""
    <div class="metric-card" style="background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);">
        <h4>💧 Avg Rainfall</h4>
        <h2>{avg_rainfall:.0f}</h2>
        <p>mm</p>
    </div>
    """, unsafe_allow_html=True)

with col4:
    avg_co2 = filtered_df['CO2_Emissions_MT'].mean() if 'CO2_Emissions_MT' in filtered_df.columns else 0
    st.markdown(f"""
    <div class="metric-card" style="background: linear-gradient(135deg, #fa709a 0%, #fee140 100%);">
        <h4>🏭 Avg CO₂</h4>
        <h2>{avg_co2:.1f}</h2>
        <p>MT</p>
    </div>
    """, unsafe_allow_html=True)

# Visualizations
st.markdown("---")
st.markdown("## 📊 Data Visualizations")

tab1, tab2, tab3, tab4 = st.tabs(["📈 Trends", "🌡️ Climate Impact", "🌍 Geographic", "📉 Distributions"])

with tab1:
    st.markdown("### Yield Trends Over Time (MongoDB Aggregation)")
    
    if 'Year' in filtered_df.columns and 'Crop_Yield_MT_per_HA' in filtered_df.columns:
        # Use MongoDB aggregation for time series
        from db_connection import get_time_series_aggregation
        
        time_series = get_time_series_aggregation(
            country=selected_country if selected_country != 'All' else None,
            crop=selected_crop if selected_crop != 'All' else None
        )
        
        if time_series:
            yearly_yield = pd.DataFrame(time_series)
            yearly_yield.columns = ['Year', 'Avg_Yield', 'Avg_Temp', 'Avg_Rainfall', 'Count']
            
            # Filter by year range
            yearly_yield = yearly_yield[
                (yearly_yield['Year'] >= year_range[0]) & 
                (yearly_yield['Year'] <= year_range[1])
            ]
            
            fig = px.line(
                yearly_yield,
                x='Year',
                y='Avg_Yield',
                title='Average Crop Yield Trend (Aggregated via MongoDB)',
                labels={'Avg_Yield': 'Yield (MT/HA)', 'Year': 'Year'},
                markers=True
            )
            fig.update_traces(line_color='#2ecc71', line_width=3)
            fig.update_layout(hovermode='x unified', height=400)
            st.plotly_chart(fig, use_container_width=True)
            
            st.info(f"📊 MongoDB Aggregation: Computed averages across {yearly_yield['Count'].sum():,} records")
            
            # Download option
            csv = yearly_yield.to_csv(index=False)
            st.download_button(
                label="📥 Download Trend Data",
                data=csv,
                file_name="yield_trend.csv",
                mime="text/csv"
            )
        else:
            st.warning("No time series data available for selected filters")

with tab2:
    st.markdown("### Climate Variable Relationships & Actionable Insights")
    
    # Calculate correlations for insights
    from scipy.stats import pearsonr
    
    col_left, col_right = st.columns(2)
    
    with col_left:
        if 'Total_Precipitation_mm' in filtered_df.columns and 'Crop_Yield_MT_per_HA' in filtered_df.columns:
            # Clean data
            clean_data = filtered_df[['Total_Precipitation_mm', 'Crop_Yield_MT_per_HA']].dropna()
            
            if len(clean_data) > 10:
                # Calculate correlation
                corr, p_value = pearsonr(clean_data['Total_Precipitation_mm'], clean_data['Crop_Yield_MT_per_HA'])
                
                fig = px.scatter(
                    clean_data.sample(min(1000, len(clean_data))),
                    x='Total_Precipitation_mm',
                    y='Crop_Yield_MT_per_HA',
                    title=f'Rainfall vs Yield (r={corr:.3f})',
                    labels={'Total_Precipitation_mm': 'Rainfall (mm)', 'Crop_Yield_MT_per_HA': 'Yield (MT/HA)'},
                    trendline='ols',
                    opacity=0.6
                )
                fig.update_layout(height=400)
                st.plotly_chart(fig, use_container_width=True)
                
                # Actionable Insight
                optimal_rainfall = clean_data.nlargest(int(len(clean_data)*0.1), 'Crop_Yield_MT_per_HA')['Total_Precipitation_mm'].mean()
                
                if corr > 0.3:
                    st.success(f"""
                    **💧 Actionable Insight:** Rainfall shows positive correlation ({corr:.3f}) with yield. 
                    Top 10% yields achieved at ~{optimal_rainfall:.0f}mm rainfall. 
                    **Recommendation:** Ensure irrigation targets this range during dry seasons.
                    """)
                elif corr < -0.3:
                    st.warning(f"""
                    **⚠️ Actionable Insight:** Negative correlation ({corr:.3f}) detected - excess rainfall may be harmful.
                    **Recommendation:** Invest in drainage systems and flood-resistant varieties.
                    """)
                else:
                    st.info(f"""
                    **📊 Insight:** Weak correlation ({corr:.3f}) suggests other factors dominate.
                    Optimal yields at ~{optimal_rainfall:.0f}mm, but variability is high.
                    """)
    
    with col_right:
        if 'Average_Temperature_C' in filtered_df.columns and 'Crop_Yield_MT_per_HA' in filtered_df.columns:
            clean_data = filtered_df[['Average_Temperature_C', 'Crop_Yield_MT_per_HA']].dropna()
            
            if len(clean_data) > 10:
                corr, p_value = pearsonr(clean_data['Average_Temperature_C'], clean_data['Crop_Yield_MT_per_HA'])
                
                color_col = 'Crop_Type' if 'Crop_Type' in clean_data.columns else None
                fig = px.scatter(
                    clean_data,
                    x='Average_Temperature_C',
                    y='Crop_Yield_MT_per_HA',
                    color=color_col,
                    title=f'Temperature vs Yield (r={corr:.3f})',
                    trendline='ols',
                    opacity=0.6
                )

                fig.update_layout(height=400)
                st.plotly_chart(fig, use_container_width=True)
                
                # Find optimal temperature range
                optimal_temp = clean_data.nlargest(int(len(clean_data)*0.1), 'Crop_Yield_MT_per_HA')['Average_Temperature_C'].mean()
                
                if optimal_temp < 20:
                    st.info(f"""
                    **🌡️ Actionable Insight:** Optimal yields at ~{optimal_temp:.1f}°C (cool climate crops).
                    **Recommendation:** Suitable for wheat, barley, potatoes. Climate warming may reduce productivity.
                    """)
                elif optimal_temp > 28:
                    st.warning(f"""
                    **🌡️ Actionable Insight:** High-temperature crops ({optimal_temp:.1f}°C optimal).
                    **Recommendation:** Focus on heat-tolerant varieties. Rising temps may benefit in cooler regions but harm in hot zones.
                    """)
                else:
                    st.success(f"""
                    **🌡️ Actionable Insight:** Moderate temperature range ({optimal_temp:.1f}°C) is optimal.
                    **Recommendation:** Maintain this range through planting date adjustments and variety selection.
                    """)
    
    # Add climate sweet spot analysis
    st.markdown("---")
    st.markdown("### 🎯 Climate 'Sweet Spot' Analysis")
    
    if all(col in filtered_df.columns for col in ['Average_Temperature_C', 'Total_Precipitation_mm', 'Crop_Yield_MT_per_HA']):
        # Identify top 10% yield conditions
        top_10_pct = filtered_df.nlargest(int(len(filtered_df)*0.1), 'Crop_Yield_MT_per_HA')
        
        col_sweet1, col_sweet2, col_sweet3 = st.columns(3)
        
        with col_sweet1:
            st.metric(
                "🌡️ Optimal Temperature Range", 
                f"{top_10_pct['Average_Temperature_C'].min():.1f}°C - {top_10_pct['Average_Temperature_C'].max():.1f}°C",
                f"Avg: {top_10_pct['Average_Temperature_C'].mean():.1f}°C"
            )
        
        with col_sweet2:
            st.metric(
                "💧 Optimal Rainfall Range",
                f"{top_10_pct['Total_Precipitation_mm'].min():.0f} - {top_10_pct['Total_Precipitation_mm'].max():.0f}mm",
                f"Avg: {top_10_pct['Total_Precipitation_mm'].mean():.0f}mm"
            )
        
        with col_sweet3:
            avg_top_yield = top_10_pct['Crop_Yield_MT_per_HA'].mean()
            avg_all_yield = filtered_df['Crop_Yield_MT_per_HA'].mean()
            improvement = ((avg_top_yield - avg_all_yield) / avg_all_yield) * 100
            
            st.metric(
                "📈 Yield Potential",
                f"{avg_top_yield:.2f} MT/HA",
                f"+{improvement:.1f}% vs average"
            )
        
        st.success(f"""
        **🎯 Strategic Recommendation:** Achieving conditions within the optimal ranges above can increase yields by up to {improvement:.1f}%.
        Focus investments on irrigation, drainage, and climate-adaptive varieties to maintain these conditions.
        """)

with tab3:
    st.markdown("### Geographic Distribution (MongoDB Aggregation)")
    
    if 'Country' in filtered_df.columns and 'Crop_Yield_MT_per_HA' in filtered_df.columns:
        # Use MongoDB aggregation for top countries
        from db_connection import get_country_rankings
        
        top_countries_data = get_country_rankings(metric='Crop_Yield_MT_per_HA', limit=15)
        
        if top_countries_data:
            # Convert to DataFrame
            countries_df = pd.DataFrame(top_countries_data)
            countries_df.columns = ['Country', 'Avg_Yield', 'Records']
            
            fig = px.bar(
                countries_df,
                x='Avg_Yield',
                y='Country',
                orientation='h',
                title='Top 15 Countries by Average Yield (MongoDB Aggregated)',
                labels={'Avg_Yield': 'Average Yield (MT/HA)', 'Country': 'Country'},
                color='Avg_Yield',
                color_continuous_scale='Greens',
                hover_data=['Records']
            )
            fig.update_layout(height=500, showlegend=False)
            st.plotly_chart(fig, use_container_width=True)
            
            st.success(f"✅ MongoDB computed rankings across {countries_df['Records'].sum():,} total records")
        else:
            st.warning("No country data available")

with tab4:
    st.markdown("### Statistical Distributions")
    
    col_a, col_b = st.columns(2)
    
    with col_a:
        if 'Crop_Yield_MT_per_HA' in filtered_df.columns:
            fig = px.histogram(
                filtered_df,
                x='Crop_Yield_MT_per_HA',
                nbins=50,
                title='Yield Distribution',
                labels={'Crop_Yield_MT_per_HA': 'Yield (MT/HA)'},
                color_discrete_sequence=['#2ecc71']
            )
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)
    
    with col_b:
        if 'Total_Precipitation_mm' in filtered_df.columns:
            fig = px.box(
                filtered_df,
                y='Total_Precipitation_mm',
                title='Rainfall Distribution',
                labels={'Total_Precipitation_mm': 'Rainfall (mm)'},
                color_discrete_sequence=['#3498db']
            )
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)

# Data Table
st.markdown("---")
st.markdown("## 📋 Data Preview")

st.dataframe(
    filtered_df.head(100),
    use_container_width=True,
    height=400
)

# MongoDB Aggregation Insights
st.markdown("---")
st.markdown("## 🔍 Advanced MongoDB Aggregation Insights")

tab_agg1, tab_agg2, tab_agg3 = st.tabs(["📊 Crop Performance", "🌍 Regional Analysis", "⚡ Extreme Patterns"])

with tab_agg1:
    st.markdown("### Crop Performance Analysis (MongoDB Aggregation Pipeline)")
    
    if 'Crop_Type' in df.columns:
        pipeline = [
            {'$group': {
                '_id': '$Crop_Type',
                'avg_yield': {'$avg': '$Crop_Yield_MT_per_HA'},
                'max_yield': {'$max': '$Crop_Yield_MT_per_HA'},
                'min_yield': {'$min': '$Crop_Yield_MT_per_HA'},
                'std_dev': {'$stdDevPop': '$Crop_Yield_MT_per_HA'},
                'count': {'$sum': 1}
            }},
            {'$sort': {'avg_yield': -1}}
        ]
        
        results = handler.aggregate('climate_agriculture_data', pipeline)
        
        if results:
            agg_df = pd.DataFrame(results)
            agg_df.columns = ['Crop Type', 'Avg Yield', 'Max Yield', 'Min Yield', 'Std Dev', 'Records']
            
            st.dataframe(
                agg_df.style.background_gradient(subset=['Avg Yield'], cmap='Greens'),
                use_container_width=True
            )
            
            st.info("✅ **MongoDB Aggregation**: Used `$group`, `$avg`, `$max`, `$min`, `$stdDevPop` stages")

with tab_agg2:
    st.markdown("### Regional Climate-Yield Analysis (Complex Aggregation)")
    
    # Complex aggregation: Group by country, calculate correlations
    pipeline = [
        {
            '$group': {
                '_id': '$Country',
                'avg_yield': {'$avg': '$Crop_Yield_MT_per_HA'},
                'avg_temp': {'$avg': '$Average_Temperature_C'},
                'avg_rainfall': {'$avg': '$Total_Precipitation_mm'},
                'yield_variance': {'$stdDevPop': '$Crop_Yield_MT_per_HA'},
                'years_tracked': {'$addToSet': '$Year'},
                'crops': {'$addToSet': '$Crop_Type'},
                'total_records': {'$sum': 1}
            }
        },
        {
            '$project': {
                'country': '$_id',
                'avg_yield': 1,
                'avg_temp': 1,
                'avg_rainfall': 1,
                'yield_variance': 1,
                'years_count': {'$size': '$years_tracked'},
                'crop_diversity': {'$size': '$crops'},
                'total_records': 1
            }
        },
        {'$sort': {'avg_yield': -1}},
        {'$limit': 20}
    ]
    
    regional_results = handler.aggregate('climate_agriculture_data', pipeline)
    
    if regional_results:
        regional_df = pd.DataFrame(regional_results)
        
        st.dataframe(
            regional_df[[col for col in regional_df.columns if col != '_id']],
            use_container_width=True,
            height=400
        )
        
        st.success("✅ **MongoDB Pipeline**: Used `$group`, `$project`, `$addToSet`, `$size`, `$sort`, `$limit`")

with tab_agg3:
    st.markdown("### Extreme Weather Patterns (Statistical Aggregation)")
    
    from db_connection import get_extreme_weather_analysis
    
    extreme_data = get_extreme_weather_analysis()
    
    if extreme_data:
        extreme_df = pd.DataFrame(extreme_data)
        extreme_df.columns = ['Country', 'Temp Variance', 'Rainfall Variance', 'Years Tracked']
        
        st.markdown("**Countries with Highest Climate Variability:**")
        st.dataframe(
            extreme_df.head(15).style.background_gradient(subset=['Temp Variance', 'Rainfall Variance'], cmap='Reds'),
            use_container_width=True
        )
        
        st.info("✅ **MongoDB Aggregation**: Used nested `$group` stages with `$stdDevPop` for variance calculation")

# Footer
st.markdown("---")
st.info("💡 **Tip:** Use the sidebar filters to explore specific countries, crops, and time periods. Charts update automatically!")