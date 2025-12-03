import streamlit as st
import pandas as pd
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))
from db_connection import get_mongo_handler

#st.set_page_config(page_title="Admin Panel", page_icon="🗂️", layout="wide")

st.title("🗂️ Database Administration Panel")
st.markdown("### Manage Climate Agriculture Data")

# MongoDB handler
handler = get_mongo_handler()

# Tabs for different admin functions
tab1, tab2, tab3, tab4 = st.tabs(["📤 Upload Data", "📊 View Data", "🔍 Search & Filter", "🗑️ Delete Records"])

with tab1:
    st.markdown("## 📤 Upload CSV to MongoDB")
    
    st.info("Upload a CSV file to import data into the MongoDB database")
    
    uploaded_file = st.file_uploader(
        "Choose a CSV file",
        type=['csv'],
        help="Upload climate agriculture dataset in CSV format"
    )
    
    if uploaded_file is not None:
        try:
            # Read CSV
            df = pd.read_csv(uploaded_file)
            
            st.success(f"✅ File loaded: {len(df)} records, {len(df.columns)} columns")
            
            # Preview
            st.markdown("### 📋 Data Preview")
            st.dataframe(df.head(20), use_container_width=True)
            
            # Collection name
            collection_name = st.text_input(
                "Collection Name",
                value="climate_agriculture_data",
                help="Name of the MongoDB collection to store data"
            )
            
            # Upload options
            col_opt1, col_opt2 = st.columns(2)
            
            with col_opt1:
                clear_existing = st.checkbox(
                    "Clear existing data before upload",
                    value=False,
                    help="WARNING: This will delete all existing records in the collection"
                )
            
            with col_opt2:
                create_index = st.checkbox(
                    "Create indexes on Year and Country",
                    value=True,
                    help="Improve query performance"
                )
            
            # Upload button
            if st.button("🚀 Upload to MongoDB", type="primary"):
                with st.spinner("Uploading data..."):
                    
                    # Clear collection if requested
                    if clear_existing:
                        handler.drop_collection(collection_name)
                        st.warning("⚠️ Existing collection dropped")
                    
                    # Insert data
                    success = handler.insert_dataframe(df, collection_name)
                    
                    if success:
                        st.success(f"✅ Successfully uploaded {len(df)} records to {collection_name}")
                        
                        # Create indexes
                        if create_index:
                            if 'Year' in df.columns:
                                handler.create_index(collection_name, 'Year')
                            if 'Country' in df.columns:
                                handler.create_index(collection_name, 'Country')
                            st.success("✅ Indexes created")
                        
                        # Clear cache to reload data
                        st.cache_data.clear()
                    else:
                        st.error("❌ Upload failed")
        
        except Exception as e:
            st.error(f"❌ Error processing file: {e}")

with tab2:
    st.markdown("## 📊 View Database Collections")
    
    # Get collections
    if handler.db is not None:
        collections = handler.db.list_collection_names()
        
        if collections:
            st.success(f"Found {len(collections)} collections")
            
            selected_collection = st.selectbox("Select Collection", collections)
            
            # Get collection stats
            stats = handler.get_collection_stats(selected_collection)
            
            col_stat1, col_stat2, col_stat3 = st.columns(3)
            
            with col_stat1:
                st.metric("📊 Total Records", f"{stats['count']:,}")
            
            with col_stat2:
                st.metric("📋 Fields", len(stats['fields']))
            
            with col_stat3:
                st.metric("💾 Est. Size", f"{stats['size_mb']:.2f} MB")
            
            # Display fields
            st.markdown("### 📝 Schema (Fields)")
            st.write(", ".join(stats['fields']))
            
            # Load and display data
            st.markdown("### 📋 Data Preview")
            
            limit = st.slider("Number of records to display", 10, 500, 100, step=10)
            
            df = handler.query_to_dataframe(selected_collection, limit=limit)
            
            if not df.empty:
                st.dataframe(df, use_container_width=True, height=400)
                
                # Download option
                csv = df.to_csv(index=False)
                st.download_button(
                    "📥 Download as CSV",
                    data=csv,
                    file_name=f"{selected_collection}_export.csv",
                    mime="text/csv"
                )
            else:
                st.warning("No data found in collection")
        else:
            st.warning("⚠️ No collections found in database")

with tab3:
    st.markdown("## 🔍 Search & Filter Data")
    
    if handler.db is not None:
        collections = handler.db.list_collection_names()
        
        if collections:
            search_collection = st.selectbox("Select Collection to Search", collections, key="search_coll")
            
            # Get sample document for field names
            sample = handler.get_collection(search_collection).find_one()
            
            if sample:
                fields = [k for k in sample.keys() if k != '_id']
                
                col_search1, col_search2 = st.columns(2)
                
                with col_search1:
                    search_field = st.selectbox("Search Field", fields)
                
                with col_search2:
                    search_value = st.text_input("Search Value", placeholder="Enter value to search")
                
                if st.button("🔎 Search"):
                    if search_value:
                        query = {search_field: {"$regex": search_value, "$options": "i"}}
                        results = handler.query_to_dataframe(search_collection, query=query, limit=100)
                        
                        if not results.empty:
                            st.success(f"✅ Found {len(results)} matching records")
                            st.dataframe(results, use_container_width=True)
                            
                            # Download
                            csv = results.to_csv(index=False)
                            st.download_button(
                                "📥 Download Results",
                                data=csv,
                                file_name=f"search_results_{search_field}_{search_value}.csv",
                                mime="text/csv"
                            )
                        else:
                            st.warning("No matching records found")
                    else:
                        st.warning("Please enter a search value")
                
                # Advanced Filter
                st.markdown("---")
                st.markdown("### 🎯 Advanced Filters")
                
                with st.expander("Configure Advanced Filters"):
                    filter_field = st.selectbox("Filter Field", fields, key="filter_field")
                    
                    operator = st.selectbox(
                        "Operator",
                        ["equals", "greater than", "less than", "contains"],
                        key="operator"
                    )
                    
                    filter_value = st.text_input("Filter Value", key="filter_value")
                    
                    if st.button("Apply Filter"):
                        if filter_value:
                            if operator == "equals":
                                query = {filter_field: filter_value}
                            elif operator == "greater than":
                                try:
                                    query = {filter_field: {"$gt": float(filter_value)}}
                                except:
                                    st.error("Value must be numeric for comparison")
                                    query = {}
                            elif operator == "less than":
                                try:
                                    query = {filter_field: {"$lt": float(filter_value)}}
                                except:
                                    st.error("Value must be numeric for comparison")
                                    query = {}
                            else:  # contains
                                query = {filter_field: {"$regex": filter_value, "$options": "i"}}
                            
                            if query:
                                results = handler.query_to_dataframe(search_collection, query=query, limit=200)
                                
                                if not results.empty:
                                    st.success(f"✅ Found {len(results)} records")
                                    st.dataframe(results, use_container_width=True)
                                else:
                                    st.warning("No records match the filter")

with tab4:
    st.markdown("## 🗑️ Delete Records")
    
    st.warning("⚠️ **Warning:** Deletion is permanent and cannot be undone!")
    
    if handler.db is not None:
        collections = handler.db.list_collection_names()
        
        if collections:
            delete_collection = st.selectbox("Select Collection", collections, key="delete_coll")
            
            st.markdown("### Delete Options")
            
            delete_option = st.radio(
                "Choose deletion method",
                ["Delete by Filter", "Delete Entire Collection"],
                help="Select how you want to delete records"
            )
            
            if delete_option == "Delete by Filter":
                col_del1, col_del2 = st.columns(2)
                
                with col_del1:
                    # Get fields
                    sample = handler.get_collection(delete_collection).find_one()
                    if sample:
                        fields = [k for k in sample.keys() if k != '_id']
                        delete_field = st.selectbox("Field", fields)
                
                with col_del2:
                    delete_value = st.text_input("Value to Delete")
                
                confirm_delete = st.checkbox("I understand this action cannot be undone")
                
                if st.button("🗑️ Delete Records", type="primary", disabled=not confirm_delete):
                    if delete_value:
                        query = {delete_field: delete_value}
                        count = handler.delete_documents(delete_collection, query, multi=True)
                        
                        if count > 0:
                            st.success(f"✅ Deleted {count} records")
                            st.cache_data.clear()
                        else:
                            st.info("No matching records found")
                    else:
                        st.warning("Please enter a value")
            
            else:  # Delete entire collection
                st.error("🚨 This will delete ALL data in the collection!")
                
                confirm_text = st.text_input(
                    "Type the collection name to confirm deletion:",
                    placeholder=delete_collection
                )
                
                if st.button("🗑️ DELETE ENTIRE COLLECTION", type="primary"):
                    if confirm_text == delete_collection:
                        success = handler.drop_collection(delete_collection)
                        if success:
                            st.success(f"✅ Collection '{delete_collection}' deleted")
                            st.cache_data.clear()
                            st.rerun()
                    else:
                        st.error("❌ Collection name doesn't match. Deletion cancelled.")

# Database Statistics
st.markdown("---")
st.markdown("## 📈 Database Statistics")

if handler.db is not None:
    collections = handler.db.list_collection_names()
    
    if collections:
        total_records = 0
        stats_data = []
        
        for coll in collections:
            stats = handler.get_collection_stats(coll)
            total_records += stats['count']
            stats_data.append({
                'Collection': coll,
                'Records': stats['count'],
                'Fields': len(stats['fields']),
                'Est. Size (MB)': round(stats['size_mb'], 2)
            })
        
        stats_df = pd.DataFrame(stats_data)
        
        col_stats1, col_stats2, col_stats3 = st.columns(3)
        
        with col_stats1:
            st.metric("Total Collections", len(collections))
        
        with col_stats2:
            st.metric("Total Records", f"{total_records:,}")
        
        with col_stats3:
            total_size = stats_df['Est. Size (MB)'].sum()
            st.metric("Total Size", f"{total_size:.2f} MB")
        
        st.dataframe(stats_df, use_container_width=True)
    else:
        st.info("📭 Database is empty. Upload data to get started!")

# Footer
st.markdown("---")
st.info("""
💡 **Tips:**
- Always backup data before deletion
- Use indexes to improve query performance
- Monitor collection sizes regularly
- Clear Streamlit cache after major updates
""")