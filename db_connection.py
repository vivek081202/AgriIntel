"""
MongoDB Connection Handler
Manages database connections and operations for the AgriIntel platform
"""

from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
import pandas as pd
import streamlit as st
from typing import Dict, List, Any, Optional
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MongoDBHandler:
    """
    Handles all MongoDB operations for the AgriIntel application
    """
    
    def __init__(self, uri: str = "mongodb://localhost:27017/", db_name: str = "AgriIntel"):
        """
        Initialize MongoDB connection
        
        Args:
            uri: MongoDB connection URI
            db_name: Database name
        """
        self.uri = uri
        self.db_name = db_name
        self.client = None
        self.db = None
        self.connect()
    
    def connect(self) -> bool:
        """
        Establish connection to MongoDB
        
        Returns:
            bool: True if connection successful, False otherwise
        """
        try:
            self.client = MongoClient(
                self.uri,
                serverSelectionTimeoutMS=5000,
                connectTimeoutMS=5000
            )
            # Test connection
            self.client.admin.command('ping')
            self.db = self.client[self.db_name]
            logger.info(f"Successfully connected to MongoDB: {self.db_name}")
            return True
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            st.error(f"⚠️ MongoDB Connection Failed: {e}")
            return False
    
    def get_collection(self, collection_name: str):
        """
        Get a MongoDB collection
        
        Args:
            collection_name: Name of the collection
            
        Returns:
            Collection object or None
        """
        if self.db is not None:
            return self.db[collection_name]
        return None
    
    def insert_dataframe(self, df: pd.DataFrame, collection_name: str) -> bool:
        """
        Insert a pandas DataFrame into MongoDB collection
        
        Args:
            df: DataFrame to insert
            collection_name: Target collection name
            
        Returns:
            bool: True if successful
        """
        try:
            collection = self.get_collection(collection_name)
            # Convert DataFrame to dictionary records
            records = df.to_dict('records')
            
            # Insert records
            if records:
                result = collection.insert_many(records)
                logger.info(f"Inserted {len(result.inserted_ids)} documents into {collection_name}")
                return True
            return False
        except Exception as e:
            logger.error(f"Error inserting DataFrame: {e}")
            st.error(f"⚠️ Insert Failed: {e}")
            return False
    
    def query_to_dataframe(self, collection_name: str, query: Dict = None, 
                          projection: Dict = None, limit: int = 0) -> pd.DataFrame:
        """
        Query MongoDB and return results as DataFrame
        
        Args:
            collection_name: Collection to query
            query: MongoDB query filter
            projection: Fields to include/exclude
            limit: Maximum number of documents to return
            
        Returns:
            DataFrame with query results
        """
        try:
            collection = self.get_collection(collection_name)
            query = query or {}
            
            cursor = collection.find(query, projection).limit(limit)
            df = pd.DataFrame(list(cursor))
            
            # Remove MongoDB _id field if present
            if '_id' in df.columns:
                df = df.drop('_id', axis=1)
            
            return df
        except Exception as e:
            logger.error(f"Error querying collection: {e}")
            return pd.DataFrame()
    
    def aggregate(self, collection_name: str, pipeline: List[Dict]) -> List[Dict]:
        """
        Execute aggregation pipeline
        
        Args:
            collection_name: Collection to aggregate
            pipeline: Aggregation pipeline stages
            
        Returns:
            List of aggregation results
        """
        try:
            collection = self.get_collection(collection_name)
            results = list(collection.aggregate(pipeline))
            return results
        except Exception as e:
            logger.error(f"Error executing aggregation: {e}")
            return []
    
    def update_documents(self, collection_name: str, query: Dict, 
                        update: Dict, multi: bool = False) -> int:
        """
        Update documents in collection
        
        Args:
            collection_name: Collection to update
            query: Filter for documents to update
            update: Update operations
            multi: Update multiple documents
            
        Returns:
            Number of documents updated
        """
        try:
            collection = self.get_collection(collection_name)
            
            if multi:
                result = collection.update_many(query, update)
            else:
                result = collection.update_one(query, update)
            
            return result.modified_count
        except Exception as e:
            logger.error(f"Error updating documents: {e}")
            return 0
    
    def delete_documents(self, collection_name: str, query: Dict, 
                        multi: bool = False) -> int:
        """
        Delete documents from collection
        
        Args:
            collection_name: Collection to delete from
            query: Filter for documents to delete
            multi: Delete multiple documents
            
        Returns:
            Number of documents deleted
        """
        try:
            collection = self.get_collection(collection_name)
            
            if multi:
                result = collection.delete_many(query)
            else:
                result = collection.delete_one(query)
            
            return result.deleted_count
        except Exception as e:
            logger.error(f"Error deleting documents: {e}")
            return 0
    
    def get_collection_stats(self, collection_name: str) -> Dict:
        """
        Get statistics about a collection
        
        Args:
            collection_name: Collection name
            
        Returns:
            Dictionary with collection statistics
        """
        try:
            collection = self.get_collection(collection_name)
            count = collection.count_documents({})
            
            # Get sample document for schema
            sample = collection.find_one()
            fields = list(sample.keys()) if sample else []
            
            return {
                'count': count,
                'fields': fields,
                'size_mb': collection.estimated_document_count() * 0.001  # Rough estimate
            }
        except Exception as e:
            logger.error(f"Error getting collection stats: {e}")
            return {'count': 0, 'fields': [], 'size_mb': 0}
    
    def create_index(self, collection_name: str, field: str, 
                     order: int = ASCENDING) -> bool:
        """
        Create index on collection field
        
        Args:
            collection_name: Collection name
            field: Field to index
            order: ASCENDING or DESCENDING
            
        Returns:
            bool: True if successful
        """
        try:
            collection = self.get_collection(collection_name)
            collection.create_index([(field, order)])
            logger.info(f"Created index on {collection_name}.{field}")
            return True
        except Exception as e:
            logger.error(f"Error creating index: {e}")
            return False
    
    def drop_collection(self, collection_name: str) -> bool:
        """
        Drop entire collection
        
        Args:
            collection_name: Collection to drop
            
        Returns:
            bool: True if successful
        """
        try:
            self.db.drop_collection(collection_name)
            logger.info(f"Dropped collection: {collection_name}")
            return True
        except Exception as e:
            logger.error(f"Error dropping collection: {e}")
            return False
    
    def close(self):
        """Close MongoDB connection"""
        if self.client:
            self.client.close()
            logger.info("MongoDB connection closed")


# Singleton instance for app-wide use
@st.cache_resource
def get_mongo_handler():
    """
    Get cached MongoDB handler instance
    
    Returns:
        MongoDBHandler instance
    """
    return MongoDBHandler()


# Helper functions for common operations
def load_climate_data(limit: int = 0) -> pd.DataFrame:
    """
    Load climate agriculture data from MongoDB
    
    Args:
        limit: Maximum number of records (0 = all)
        
    Returns:
        DataFrame with climate data
    """
    handler = get_mongo_handler()
    return handler.query_to_dataframe('climate_agriculture_data', limit=limit)


def save_prediction(prediction_data: Dict) -> bool:
    """
    Save prediction results to MongoDB
    
    Args:
        prediction_data: Dictionary with prediction info
        
    Returns:
        bool: True if successful
    """
    handler = get_mongo_handler()
    collection = handler.get_collection('yield_predictions')
    try:
        collection.insert_one(prediction_data)
        return True
    except Exception as e:
        logger.error(f"Error saving prediction: {e}")
        return False


def get_summary_statistics() -> Dict:
    """
    Get summary statistics from the database using MongoDB aggregation
    
    Returns:
        Dictionary with key statistics
    """
    handler = get_mongo_handler()
    pipeline = [
        {
            '$group': {
                '_id': None,
                'avg_yield': {'$avg': '$Crop_Yield_MT_per_HA'},
                'total_records': {'$sum': 1},
                'unique_countries': {'$addToSet': '$Country'},
                'unique_crops': {'$addToSet': '$Crop_Type'}
            }
        }
    ]
    
    results = handler.aggregate('climate_agriculture_data', pipeline)
    
    if results:
        stats = results[0]
        return {
            'avg_yield': round(stats.get('avg_yield', 0), 2),
            'total_records': stats.get('total_records', 0),
            'country_count': len(stats.get('unique_countries', [])),
            'crop_count': len(stats.get('unique_crops', []))
        }
    
    return {'avg_yield': 0, 'total_records': 0, 'country_count': 0, 'crop_count': 0}


def get_filtered_statistics(filters: Dict) -> Dict:
    """
    Get statistics with MongoDB filters and aggregation
    
    Args:
        filters: MongoDB query filters
    
    Returns:
        Dictionary with filtered statistics
    """
    handler = get_mongo_handler()
    pipeline = [
        {'$match': filters},
        {
            '$group': {
                '_id': None,
                'avg_yield': {'$avg': '$Crop_Yield_MT_per_HA'},
                'avg_temp': {'$avg': '$Average_Temperature_C'},
                'avg_rainfall': {'$avg': '$Total_Rainfall_mm'},
                'avg_co2': {'$avg': '$CO2_Emissions_MT'},
                'max_yield': {'$max': '$Crop_Yield_MT_per_HA'},
                'min_yield': {'$min': '$Crop_Yield_MT_per_HA'},
                'count': {'$sum': 1}
            }
        }
    ]
    
    results = handler.aggregate('climate_agriculture_data', pipeline)
    
    if results:
        return results[0]
    return {}


def get_time_series_aggregation(country: str = None, crop: str = None) -> List[Dict]:
    """
    Get time series data using MongoDB aggregation
    
    Args:
        country: Optional country filter
        crop: Optional crop filter
    
    Returns:
        List of yearly aggregated data
    """
    handler = get_mongo_handler()
    
    match_stage = {}
    if country:
        match_stage['Country'] = country
    if crop:
        match_stage['Crop_Type'] = crop
    
    pipeline = [
        {'$match': match_stage} if match_stage else {'$match': {}},
        {
            '$group': {
                '_id': '$Year',
                'avg_yield': {'$avg': '$Crop_Yield_MT_per_HA'},
                'avg_temp': {'$avg': '$Average_Temperature_C'},
                'avg_rainfall': {'$avg': '$Total_Rainfall_mm'},
                'count': {'$sum': 1}
            }
        },
        {'$sort': {'_id': 1}}
    ]
    
    return handler.aggregate('climate_agriculture_data', pipeline)


def get_country_rankings(metric: str = 'Crop_Yield_MT_per_HA', limit: int = 15) -> List[Dict]:
    """
    Get country rankings using MongoDB aggregation
    
    Args:
        metric: Field to rank by
        limit: Number of top countries
    
    Returns:
        List of ranked countries
    """
    handler = get_mongo_handler()
    
    pipeline = [
        {
            '$group': {
                '_id': '$Country',
                'avg_value': {'$avg': f'${metric}'},
                'count': {'$sum': 1}
            }
        },
        {'$sort': {'avg_value': -1}},
        {'$limit': limit}
    ]
    
    return handler.aggregate('climate_agriculture_data', pipeline)


def get_extreme_weather_analysis() -> List[Dict]:
    """
    Analyze extreme weather patterns using MongoDB aggregation
    
    Returns:
        List of extreme weather statistics
    """
    handler = get_mongo_handler()
    
    pipeline = [
        {
            '$group': {
                '_id': {
                    'country': '$Country',
                    'year': '$Year'
                },
                'avg_temp': {'$avg': '$Average_Temperature_C'},
                'avg_rainfall': {'$avg': '$Total_Rainfall_mm'},
                'records': {'$sum': 1}
            }
        },
        {
            '$group': {
                '_id': '$_id.country',
                'temp_variance': {'$stdDevPop': '$avg_temp'},
                'rainfall_variance': {'$stdDevPop': '$avg_rainfall'},
                'years_tracked': {'$sum': 1}
            }
        },
        {'$sort': {'temp_variance': -1}}
    ]
    
    return handler.aggregate('climate_agriculture_data', pipeline)


def get_crop_performance_by_region(crop: str = None) -> List[Dict]:
    """
    Analyze crop performance across regions using MongoDB
    
    Args:
        crop: Optional crop type filter
    
    Returns:
        List of regional performance data
    """
    handler = get_mongo_handler()
    
    match_stage = {'Crop_Type': crop} if crop else {}
    
    pipeline = [
        {'$match': match_stage},
        {
            '$group': {
                '_id': {
                    'country': '$Country',
                    'crop': '$Crop_Type'
                },
                'avg_yield': {'$avg': '$Crop_Yield_MT_per_HA'},
                'avg_temp': {'$avg': '$Average_Temperature_C'},
                'avg_rainfall': {'$avg': '$Total_Rainfall_mm'},
                'years': {'$addToSet': '$Year'}
            }
        },
        {'$sort': {'avg_yield': -1}}
    ]
    
    return handler.aggregate('climate_agriculture_data', pipeline)