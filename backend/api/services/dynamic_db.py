# api/services/dynamic_db.py
"""
Dynamic database connection manager for user-connected databases.
"""

import logging
from typing import Optional, Dict, Any
from urllib.parse import quote_plus

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from pymongo import MongoClient
from pymongo.database import Database as MongoDatabase

logger = logging.getLogger(__name__)


class DynamicDatabaseManager:
    """Manages dynamic database connections for users."""
    
    def __init__(self):
        self._sql_engines: Dict[str, Engine] = {}
        self._mongo_clients: Dict[str, MongoClient] = {}
    
    def get_sql_engine(self, db_connection) -> Engine:
        """Get or create SQLAlchemy engine for a database connection."""
        cache_key = f"sql_{db_connection.id}"
        
        if cache_key in self._sql_engines:
            engine = self._sql_engines[cache_key]
            try:
                # Test connection
                with engine.connect() as conn:
                    conn.execute(text("SELECT 1"))
                return engine
            except SQLAlchemyError:
                # Connection stale, remove from cache
                del self._sql_engines[cache_key]
        
        # Build connection URL
        connection_url = self._build_sql_connection_url(db_connection)
        
        engine = create_engine(
            connection_url,
            pool_size=5,
            max_overflow=10,
            pool_timeout=30,
            pool_recycle=1800
        )
        
        self._sql_engines[cache_key] = engine
        return engine
    
    def _build_sql_connection_url(self, db_connection) -> str:
        """Build SQLAlchemy connection URL from database connection."""
        db_type = db_connection.db_type
        host = db_connection.host
        port = db_connection.port
        database = db_connection.database_name
        username = quote_plus(db_connection.username) if db_connection.username else None
        password = quote_plus(db_connection.password) if db_connection.password else None
        
        if db_type == 'postgresql':
            driver = 'postgresql+psycopg2'
            default_port = 5432
        elif db_type == 'mysql':
            driver = 'mysql+pymysql'
            default_port = 3306
        else:
            raise ValueError(f"Unsupported SQL database type: {db_type}")
        
        port = port or default_port
        
        if username and password:
            url = f"{driver}://{username}:{password}@{host}:{port}/{database}"
        elif username:
            url = f"{driver}://{username}@{host}:{port}/{database}"
        else:
            url = f"{driver}://{host}:{port}/{database}"
        
        return url
    
    def get_mongo_db(self, db_connection) -> MongoDatabase:
        """Get or create MongoDB database connection."""
        cache_key = f"mongo_{db_connection.id}"
        
        if cache_key in self._mongo_clients:
            client = self._mongo_clients[cache_key]
            try:
                # Test connection
                client.admin.command('ping')
                return client[db_connection.database_name]
            except Exception:
                # Connection stale, remove from cache
                del self._mongo_clients[cache_key]
        
        # Build connection URL
        connection_url = self._build_mongo_connection_url(db_connection)
        
        client = MongoClient(connection_url, serverSelectionTimeoutMS=5000)
        
        # Verify connection
        client.admin.command('ping')
        
        self._mongo_clients[cache_key] = client
        return client[db_connection.database_name]
    
    def _build_mongo_connection_url(self, db_connection) -> str:
        """Build MongoDB connection URL from database connection."""
        host = db_connection.host
        port = db_connection.port or 27017
        database = db_connection.database_name
        username = db_connection.username
        password = db_connection.password
        
        if username and password:
            username_enc = quote_plus(username)
            password_enc = quote_plus(password)
            url = f"mongodb://{username_enc}:{password_enc}@{host}:{port}/{database}"
        else:
            url = f"mongodb://{host}:{port}/{database}"
        
        return url
    
    def test_sql_connection(self, db_connection) -> Dict[str, Any]:
        """Test SQL database connection."""
        try:
            connection_url = self._build_sql_connection_url(db_connection)
            engine = create_engine(connection_url)
            
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            
            engine.dispose()
            
            return {
                'success': True,
                'message': 'Connection successful'
            }
        except Exception as e:
            logger.error(f"SQL connection test failed: {str(e)}")
            return {
                'success': False,
                'message': f'Connection failed: {str(e)}'
            }
    
    def test_mongo_connection(self, db_connection) -> Dict[str, Any]:
        """Test MongoDB connection."""
        try:
            connection_url = self._build_mongo_connection_url(db_connection)
            client = MongoClient(connection_url, serverSelectionTimeoutMS=5000)
            
            # Test connection
            client.admin.command('ping')
            
            # Get database info
            db = client[db_connection.database_name]
            collections = db.list_collection_names()
            
            client.close()
            
            return {
                'success': True,
                'message': 'Connection successful',
                'collections': collections[:10]  # Return first 10 collections
            }
        except Exception as e:
            logger.error(f"MongoDB connection test failed: {str(e)}")
            return {
                'success': False,
                'message': f'Connection failed: {str(e)}'
            }
    
    def get_sql_schema(self, db_connection) -> Dict[str, Any]:
        """Get schema information for SQL database."""
        try:
            engine = self.get_sql_engine(db_connection)
            db_type = db_connection.db_type
            
            with engine.connect() as conn:
                if db_type == 'postgresql':
                    # Get tables
                    result = conn.execute(text("""
                        SELECT table_name 
                        FROM information_schema.tables 
                        WHERE table_schema = 'public'
                        ORDER BY table_name
                    """))
                    tables = [row[0] for row in result]
                    
                    # Get columns for each table
                    schema = {}
                    for table in tables:
                        result = conn.execute(text(f"""
                            SELECT column_name, data_type, is_nullable
                            FROM information_schema.columns
                            WHERE table_schema = 'public' AND table_name = :table
                            ORDER BY ordinal_position
                        """), {'table': table})
                        schema[table] = [
                            {'name': row[0], 'type': row[1], 'nullable': row[2]}
                            for row in result
                        ]
                    
                    return {
                        'success': True,
                        'tables': tables,
                        'schema': schema
                    }
                    
                elif db_type == 'mysql':
                    database = db_connection.database_name
                    
                    result = conn.execute(text(f"""
                        SELECT table_name 
                        FROM information_schema.tables 
                        WHERE table_schema = :db
                        ORDER BY table_name
                    """), {'db': database})
                    tables = [row[0] for row in result]
                    
                    schema = {}
                    for table in tables:
                        result = conn.execute(text(f"""
                            SELECT column_name, data_type, is_nullable
                            FROM information_schema.columns
                            WHERE table_schema = :db AND table_name = :table
                            ORDER BY ordinal_position
                        """), {'db': database, 'table': table})
                        schema[table] = [
                            {'name': row[0], 'type': row[1], 'nullable': row[2]}
                            for row in result
                        ]
                    
                    return {
                        'success': True,
                        'tables': tables,
                        'schema': schema
                    }
                    
        except Exception as e:
            logger.error(f"Failed to get SQL schema: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_mongo_schema(self, db_connection) -> Dict[str, Any]:
        """Get schema information for MongoDB database."""
        try:
            db = self.get_mongo_db(db_connection)
            
            collections = db.list_collection_names()
            
            # Get sample documents for schema inference
            schema = {}
            for collection_name in collections[:20]:  # Limit to 20 collections
                collection = db[collection_name]
                sample = collection.find_one()
                if sample:
                    # Remove _id from sample for cleaner display
                    sample.pop('_id', None)
                    schema[collection_name] = list(sample.keys())
            
            return {
                'success': True,
                'collections': collections,
                'schema': schema
            }
        except Exception as e:
            logger.error(f"Failed to get MongoDB schema: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def close_all(self):
        """Close all cached connections."""
        for engine in self._sql_engines.values():
            engine.dispose()
        self._sql_engines.clear()
        
        for client in self._mongo_clients.values():
            client.close()
        self._mongo_clients.clear()
