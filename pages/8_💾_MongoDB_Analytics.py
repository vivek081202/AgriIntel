import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))
from db_connection import get_mongo_handler

#st.set_page_config(page_title="MongoDB Analytics", page_icon="💾", layout="wide")

st.title("💾 Advanced MongoDB Analytics Hub")
st.markdown("### Leveraging MongoDB Aggregation Framework for Big Data Analysis")

st.info("""
🎯 **Focus**: This page demonstrates the power of MongoDB's aggregation pipeline for processing large-scale 
climate-agriculture data without loading everything into memory. All operations are performed **directly in MongoDB**.
""")

# Get MongoDB handler
handler = get_mongo_handler()

if handler.db is None:
    st.error("⚠️ MongoDB connection failed. Please check your connection.")
    st.stop()

# Check if data exists
collection = handler.get_collection('climate_agriculture_data')
total_docs = collection.count_documents({})

if total_docs == 0:
    st.warning("⚠️ No data in database. Upload data via Admin Panel first.")
    st.stop()

st.success(f"✅ Connected to MongoDB - {total_docs:,} documents available")

# Main Analytics Sections
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🔍 Query Builder", 
    "📊 Aggregation Pipelines", 
    "📈 Statistical Analysis",
    "🌍 Geospatial Queries",
    "⚡ Performance Metrics"
])

# ===== TAB 1: QUERY BUILDER =====
with tab1:
    st.markdown("## 🔍 MongoDB Query Builder")
    st.markdown("Build and execute MongoDB queries with syntax highlighting")
    
    col_query1, col_query2 = st.columns([2, 1])
    
    with col_query1:
        st.markdown("### Query Filter")
        
        query_type = st.radio(
            "Query Type",
            ["Simple Match", "Range Query", "Complex Query", "Custom JSON"],
            horizontal=True
        )
        
        if query_type == "Simple Match":
            field = st.selectbox("Field", ['Country', 'Crop_Type', 'Year'])
            value = st.text_input("Value", "India")
            
            mongo_query = {field: value}
            
        elif query_type == "Range Query":
            field = st.selectbox("Field", ['Year', 'Average_Temperature_C', 'Total_Rainfall_mm', 'Crop_Yield_MT_per_HA'])
            min_val = st.number_input("Minimum", value=2000.0)
            max_val = st.number_input("Maximum", value=2020.0)
            
            mongo_query = {field: {'$gte': min_val, '$lte': max_val}}
            
        elif query_type == "Complex Query":
            country = st.text_input("Country", "India")
            crop = st.text_input("Crop Type", "Wheat")
            min_year = st.number_input("Min Year", value=2010)
            
            mongo_query = {
                'Country': country,
                'Crop_Type': crop,
                'Year': {'$gte': min_year}
            }
            
        else:  # Custom JSON
            json_query = st.text_area(
                "Enter MongoDB Query (JSON)",
                value='{"Country": "India", "Year": {"$gte": 2010}}',
                height=150
            )
            try:
                mongo_query = json.loads(json_query)
            except json.JSONDecodeError:
                st.error("Invalid JSON format")
                mongo_query = {}
        
        # Display query
        st.markdown("**Generated MongoDB Query:**")
        st.code(json.dumps(mongo_query, indent=2), language='json')
        
    with col_query2:
        st.markdown("### Projection")
        show_all_fields = st.checkbox("Show All Fields", value=True)
        
        if not show_all_fields:
            selected_fields = st.multiselect(
                "Select Fields to Return",
                ['Country', 'Year', 'Crop_Type', 'Crop_Yield_MT_per_HA', 
                 'Average_Temperature_C', 'Total_Rainfall_mm'],
                default=['Country', 'Year', 'Crop_Yield_MT_per_HA']
            )
            projection = {field: 1 for field in selected_fields}
            projection['_id'] = 0
        else:
            projection = {'_id': 0}
        
        limit = st.number_input("Limit Results", min_value=1, max_value=1000, value=100)
    
    # Execute Query
    if st.button("▶️ Execute Query", type="primary"):
        with st.spinner("Executing MongoDB query..."):
            try:
                results = handler.query_to_dataframe(
                    'climate_agriculture_data',
                    query=mongo_query,
                    projection=projection if not show_all_fields else None,
                    limit=limit
                )
                
                if not results.empty:
                    st.success(f"✅ Query returned {len(results)} documents")
                    
                    # Show execution stats
                    col_stat1, col_stat2, col_stat3 = st.columns(3)
                    with col_stat1:
                        st.metric("Documents", len(results))
                    with col_stat2:
                        st.metric("Fields", len(results.columns))
                    with col_stat3:
                        st.metric("Memory", f"{results.memory_usage(deep=True).sum() / 1024:.1f} KB")
                    
                    # Display results
                    st.dataframe(results, use_container_width=True, height=400)
                    
                    # Download
                    csv = results.to_csv(index=False)
                    st.download_button("📥 Download Results", csv, "query_results.csv", "text/csv")
                else:
                    st.warning("No documents match the query")
                    
            except Exception as e:
                st.error(f"Query execution failed: {e}")

# ===== TAB 2: AGGREGATION PIPELINES =====
with tab2:
    st.markdown("## 📊 MongoDB Aggregation Pipelines")
    st.markdown("Pre-built aggregation pipelines for common analytics")
    
    pipeline_type = st.selectbox(
        "Select Aggregation Pipeline",
        [
            "Yearly Yield Trends",
            "Country-wise Performance",
            "Crop Comparison",
            "Climate Impact Analysis",
            "Multi-Stage Complex Pipeline",
            "Custom Pipeline (JSON)"
        ]
    )
    
    if pipeline_type == "Yearly Yield Trends":
        st.markdown("### 📈 Aggregate Yield by Year")
        
        pipeline = [
            {
                '$group': {
                    '_id': '$Year',
                    'avg_yield': {'$avg': '$Crop_Yield_MT_per_HA'},
                    'max_yield': {'$max': '$Crop_Yield_MT_per_HA'},
                    'min_yield': {'$min': '$Crop_Yield_MT_per_HA'},
                    'total_records': {'$sum': 1}
                }
            },
            {'$sort': {'_id': 1}}
        ]
        
    elif pipeline_type == "Country-wise Performance":
        st.markdown("### 🌍 Aggregate by Country")
        
        pipeline = [
            {
                '$group': {
                    '_id': '$Country',
                    'avg_yield': {'$avg': '$Crop_Yield_MT_per_HA'},
                    'avg_temp': {'$avg': '$Average_Temperature_C'},
                    'avg_rainfall': {'$avg': '$Total_Rainfall_mm'},
                    'crop_types': {'$addToSet': '$Crop_Type'},
                    'years_tracked': {'$addToSet': '$Year'},
                    'total_records': {'$sum': 1}
                }
            },
            {
                '$project': {
                    'country': '$_id',
                    'avg_yield': 1,
                    'avg_temp': 1,
                    'avg_rainfall': 1,
                    'crop_diversity': {'$size': '$crop_types'},
                    'years_count': {'$size': '$years_tracked'},
                    'total_records': 1
                }
            },
            {'$sort': {'avg_yield': -1}},
            {'$limit': 20}
        ]
        
    elif pipeline_type == "Crop Comparison":
        st.markdown("### 🌾 Compare Crop Performance")
        
        pipeline = [
            {
                '$group': {
                    '_id': '$Crop_Type',
                    'avg_yield': {'$avg': '$Crop_Yield_MT_per_HA'},
                    'yield_std_dev': {'$stdDevPop': '$Crop_Yield_MT_per_HA'},
                    'avg_temp_required': {'$avg': '$Average_Temperature_C'},
                    'avg_rainfall_required': {'$avg': '$Total_Rainfall_mm'},
                    'countries_grown': {'$addToSet': '$Country'},
                    'total_records': {'$sum': 1}
                }
            },
            {
                '$project': {
                    'crop': '$_id',
                    'avg_yield': 1,
                    'yield_std_dev': 1,
                    'avg_temp_required': 1,
                    'avg_rainfall_required': 1,
                    'countries_count': {'$size': '$countries_grown'},
                    'total_records': 1,
                    'coefficient_of_variation': {
                        '$multiply': [
                            {'$divide': ['$yield_std_dev', '$avg_yield']},
                            100
                        ]
                    }
                }
            },
            {'$sort': {'avg_yield': -1}}
        ]
        
    elif pipeline_type == "Climate Impact Analysis":
        st.markdown("### 🌡️ Analyze Climate Variables Impact")
        
        # Bucket temperature ranges and analyze yields
        pipeline = [
            {
                '$bucket': {
                    'groupBy': '$Average_Temperature_C',
                    'boundaries': [0, 10, 15, 20, 25, 30, 35, 50],
                    'default': 'Other',
                    'output': {
                        'count': {'$sum': 1},
                        'avg_yield': {'$avg': '$Crop_Yield_MT_per_HA'},
                        'avg_rainfall': {'$avg': '$Total_Rainfall_mm'},
                        'crops': {'$addToSet': '$Crop_Type'}
                    }
                }
            },
            {
                '$project': {
                    'temp_range': '$_id',
                    'count': 1,
                    'avg_yield': 1,
                    'avg_rainfall': 1,
                    'crop_diversity': {'$size': '$crops'}
                }
            }
        ]
        
    elif pipeline_type == "Multi-Stage Complex Pipeline":
        st.markdown("### ⚙️ Complex Multi-Stage Aggregation")
        
        # Complex pipeline with multiple stages
        pipeline = [
            # Stage 1: Filter recent years
            {
                '$match': {
                    'Year': {'$gte': 2010}
                }
            },
            # Stage 2: Add computed fields
            {
                '$addFields': {
                    'yield_category': {
                        '$switch': {
                            'branches': [
                                {'case': {'$lt': ['$Crop_Yield_MT_per_HA', 3]}, 'then': 'Low'},
                                {'case': {'$lt': ['$Crop_Yield_MT_per_HA', 5]}, 'then': 'Medium'},
                            ],
                            'default': 'High'
                        }
                    }
                }
            },
            # Stage 3: Group by category and country
            {
                '$group': {
                    '_id': {
                        'category': '$yield_category',
                        'country': '$Country'
                    },
                    'count': {'$sum': 1},
                    'avg_yield': {'$avg': '$Crop_Yield_MT_per_HA'},
                    'avg_temp': {'$avg': '$Average_Temperature_C'}
                }
            },
            # Stage 4: Reshape and sort
            {
                '$project': {
                    'yield_category': '$_id.category',
                    'country': '$_id.country',
                    'count': 1,
                    'avg_yield': 1,
                    'avg_temp': 1
                }
            },
            {'$sort': {'avg_yield': -1}},
            {'$limit': 50}
        ]
        
    else:  # Custom Pipeline
        st.markdown("### 🛠️ Custom Aggregation Pipeline")
        
        pipeline_json = st.text_area(
            "Enter MongoDB Aggregation Pipeline (JSON Array)",
            value='''[
    {
        "$group": {
            "_id": "$Country",
            "avg_yield": {"$avg": "$Crop_Yield_MT_per_HA"},
            "count": {"$sum": 1}
        }
    },
    {
        "$sort": {"avg_yield": -1}
    },
    {
        "$limit": 10
    }
]''',
            height=300
        )
        
        try:
            pipeline = json.loads(pipeline_json)
        except json.JSONDecodeError:
            st.error("Invalid JSON format for pipeline")
            pipeline = []
    
    # Display pipeline
    st.markdown("**MongoDB Aggregation Pipeline:**")
    st.code(json.dumps(pipeline, indent=2), language='json')
    
    # Execute pipeline
    if st.button("▶️ Execute Aggregation", type="primary", key="exec_agg"):
        if pipeline:
            with st.spinner("Running aggregation pipeline on MongoDB..."):
                try:
                    results = handler.aggregate('climate_agriculture_data', pipeline)
                    
                    if results:
                        df_results = pd.DataFrame(results)
                        
                        st.success(f"✅ Aggregation returned {len(df_results)} documents")
                        
                        # Display results
                        st.dataframe(df_results, use_container_width=True, height=400)
                        
                        # Visualization if appropriate
                        if len(df_results) > 0 and len(df_results.columns) >= 2:
                            st.markdown("### 📊 Quick Visualization")
                            
                            numeric_cols = df_results.select_dtypes(include=['number']).columns.tolist()
                            if numeric_cols:
                                y_col = st.selectbox("Y-axis", numeric_cols)
                                x_col = st.selectbox("X-axis", df_results.columns.tolist())
                                
                                fig = px.bar(df_results.head(20), x=x_col, y=y_col, title="Aggregation Results")
                                st.plotly_chart(fig, use_container_width=True)
                        
                        # Download
                        csv = df_results.to_csv(index=False)
                        st.download_button("📥 Download", csv, "aggregation_results.csv", "text/csv")
                    else:
                        st.warning("Aggregation returned no results")
                        
                except Exception as e:
                    st.error(f"Aggregation failed: {e}")
        else:
            st.warning("Pipeline is empty")

# ===== TAB 3: STATISTICAL ANALYSIS =====
with tab3:
    st.markdown("## 📈 Statistical Analysis via MongoDB")
    st.markdown("Compute statistics directly in MongoDB without loading data")
    
    stat_type = st.selectbox(
        "Analysis Type",
        ["Descriptive Statistics", "Variance Analysis", "Percentile Analysis", "Correlation Matrix"]
    )
    
    if stat_type == "Descriptive Statistics":
        st.markdown("### 📊 Descriptive Stats for All Numeric Fields")
        
        # Aggregation for descriptive stats
        pipeline = [
            {
                '$group': {
                    '_id': None,
                    'yield_avg': {'$avg': '$Crop_Yield_MT_per_HA'},
                    'yield_min': {'$min': '$Crop_Yield_MT_per_HA'},
                    'yield_max': {'$max': '$Crop_Yield_MT_per_HA'},
                    'yield_std': {'$stdDevPop': '$Crop_Yield_MT_per_HA'},
                    'temp_avg': {'$avg': '$Average_Temperature_C'},
                    'temp_std': {'$stdDevPop': '$Average_Temperature_C'},
                    'rainfall_avg': {'$avg': '$Total_Rainfall_mm'},
                    'rainfall_std': {'$stdDevPop': '$Total_Rainfall_mm'},
                    'total_count': {'$sum': 1}
                }
            }
        ]
        
        results = handler.aggregate('climate_agriculture_data', pipeline)
        
        if results:
            stats = results[0]
            
            # Display as table
            stats_data = {
                'Metric': ['Crop Yield (MT/HA)', 'Temperature (°C)', 'Rainfall (mm)'],
                'Mean': [
                    f"{(stats.get('yield_avg') or 0):.2f}",
                    f"{(stats.get('temp_avg') or 0):.2f}",
                    f"{(stats.get('rainfall_avg') or 0):.2f}"
                ],
                'Std Dev': [
                    f"{(stats.get('yield_std') or 0):.2f}",
                    f"{(stats.get('temp_std') or 0):.2f}",
                    f"{(stats.get('rainfall_std') or 0):.2f}"
                ],
                'Min (Yield)': [f"{(stats.get('yield_min') or 0):.2f}", '-', '-'],
                'Max (Yield)': [f"{(stats.get('yield_max') or 0):.2f}", '-', '-']

            }
            
            stats_df = pd.DataFrame(stats_data)
            st.dataframe(stats_df, use_container_width=True)
            
            st.info(f"✅ Computed from {stats.get('total_count', 0):,} documents using MongoDB `$group` with `$avg`, `$stdDevPop`, `$min`, `$max`")
    
    elif stat_type == "Variance Analysis":
        st.markdown("### 📉 Variance Analysis by Groups")
        
        group_by = st.selectbox("Group By", ['Country', 'Crop_Type', 'Year'])
        
        pipeline = [
            {
                '$group': {
                    '_id': f'${group_by}',
                    'yield_avg': {'$avg': '$Crop_Yield_MT_per_HA'},
                    'yield_variance': {'$stdDevPop': '$Crop_Yield_MT_per_HA'},
                    'count': {'$sum': 1}
                }
            },
            {'$sort': {'yield_variance': -1}},
            {'$limit': 20}
        ]
        
        results = handler.aggregate('climate_agriculture_data', pipeline)
        
        if results:
            var_df = pd.DataFrame(results)
            var_df.columns = [group_by, 'Avg Yield', 'Std Dev', 'Count']
            
            st.dataframe(
                var_df.style.background_gradient(subset=['Std Dev'], cmap='Reds'),
                use_container_width=True
            )
            
            # Visualization
            fig = px.scatter(
                var_df,
                x='Avg Yield',
                y='Std Dev',
                size='Count',
                hover_data=[group_by],
                title=f'Yield Variability by {group_by}'
            )
            st.plotly_chart(fig, use_container_width=True)

# ===== TAB 4: GEOSPATIAL =====
with tab4:
    st.markdown("## 🌍 Geospatial Analysis")
    st.markdown("Country-level aggregations and geographic insights")
    
    # Top and bottom performers
    col_geo1, col_geo2 = st.columns(2)
    
    with col_geo1:
        st.markdown("### 🏆 Top Performers")
        
        top_pipeline = [
            {
                '$group': {
                    '_id': '$Country',
                    'avg_yield': {'$avg': '$Crop_Yield_MT_per_HA'},
                    'records': {'$sum': 1}
                }
            },
            {'$sort': {'avg_yield': -1}},
            {'$limit': 10}
        ]
        
        top_results = handler.aggregate('climate_agriculture_data', top_pipeline)
        
        if top_results:
            top_df = pd.DataFrame(top_results)
            top_df.columns = ['Country', 'Avg Yield', 'Records']
            st.dataframe(top_df, use_container_width=True)
    
    with col_geo2:
        st.markdown("### ⚠️ Bottom Performers")
        
        bottom_pipeline = [
            {
                '$group': {
                    '_id': '$Country',
                    'avg_yield': {'$avg': '$Crop_Yield_MT_per_HA'},
                    'records': {'$sum': 1}
                }
            },
            {'$sort': {'avg_yield': 1}},
            {'$limit': 10}
        ]
        
        bottom_results = handler.aggregate('climate_agriculture_data', bottom_pipeline)
        
        if bottom_results:
            bottom_df = pd.DataFrame(bottom_results)
            bottom_df.columns = ['Country', 'Avg Yield', 'Records']
            st.dataframe(bottom_df, use_container_width=True)

# ===== TAB 5: PERFORMANCE =====
with tab5:
    st.markdown("## ⚡ MongoDB Performance Metrics")
    
    # Collection stats
    st.markdown("### 📊 Collection Statistics")
    
    stats = handler.get_collection_stats('climate_agriculture_data')
    
    col_perf1, col_perf2, col_perf3 = st.columns(3)
    
    with col_perf1:
        st.metric("Total Documents", f"{stats['count']:,}")
    
    with col_perf2:
        st.metric("Fields", len(stats['fields']))
    
    with col_perf3:
        st.metric("Est. Size", f"{stats['size_mb']:.2f} MB")
    
    # Index information
    st.markdown("### 🔍 Indexes")
    
    indexes = list(collection.list_indexes())
    
    if indexes:
        index_data = []
        for idx in indexes:
            index_data.append({
                'Name': idx.get('name', 'N/A'),
                'Keys': str(idx.get('key', {})),
                'Unique': idx.get('unique', False)
            })
        
        index_df = pd.DataFrame(index_data)
        st.dataframe(index_df, use_container_width=True)
    else:
        st.info("No indexes found")
    
    # Query performance test
    st.markdown("### ⚡ Query Performance Test")
    
    if st.button("Run Performance Test"):
        import time
        
        with st.spinner("Testing query performance..."):
            # Test 1: Simple query
            start = time.time()
            collection.find_one({'Country': 'India'})
            simple_time = (time.time() - start) * 1000
            
            # Test 2: Aggregation
            start = time.time()
            list(collection.aggregate([{'$group': {'_id': '$Country', 'count': {'$sum': 1}}}]))
            agg_time = (time.time() - start) * 1000
            
            # Test 3: Count
            start = time.time()
            collection.count_documents({})
            count_time = (time.time() - start) * 1000
            
            # Display results
            perf_data = pd.DataFrame({
                'Operation': ['Simple Find', 'Aggregation', 'Count'],
                'Time (ms)': [simple_time, agg_time, count_time]
            })
            
            st.dataframe(perf_data, use_container_width=True)
            
            fig = px.bar(perf_data, x='Operation', y='Time (ms)', title='Query Performance')
            st.plotly_chart(fig, use_container_width=True)

# Footer
st.markdown("---")
st.success("""
✅ **MongoDB Operations Summary:**
- All queries executed directly in MongoDB
- Zero data loading to memory for aggregations
- Utilizing indexes for optimal performance
- Scalable to millions of documents
""")