# api/views/db_views.py
"""
Database connection management views.
"""

import logging
from django.utils import timezone
from rest_framework import status, generics
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from sqlalchemy import create_engine, text
from pymongo import MongoClient

from ..models import DatabaseConnection
from ..serializers import (
    DatabaseConnectionSerializer,
    DatabaseConnectionCreateSerializer,
    TestConnectionSerializer,
)
from ..logging_config import db_logger, get_logger

logger = get_logger(__name__)


class DatabaseConnectionListCreateView(generics.ListCreateAPIView):
    """List and create database connections."""
    permission_classes = [IsAuthenticated]
    
    def get_serializer_class(self):
        if self.request.method == 'POST':
            return DatabaseConnectionCreateSerializer
        return DatabaseConnectionSerializer
    
    def get_queryset(self):
        return DatabaseConnection.objects.filter(user=self.request.user, is_active=True)
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        
        if serializer.is_valid():
            connection = serializer.save()
            logger.info(
                f"Database connection created: user={request.user.username}, "
                f"name={connection.name}, type={connection.db_type}"
            )
            return Response(
                DatabaseConnectionSerializer(connection).data,
                status=status.HTTP_201_CREATED
            )
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class DatabaseConnectionDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Get, update, or delete a database connection."""
    permission_classes = [IsAuthenticated]
    serializer_class = DatabaseConnectionSerializer
    lookup_field = 'id'
    
    def get_queryset(self):
        return DatabaseConnection.objects.filter(user=self.request.user)
    
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        # Soft delete
        instance.is_active = False
        instance.save()
        logger.info(
            f"Database connection deleted: user={request.user.username}, "
            f"name={instance.name}"
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class TestConnectionView(APIView):
    """Test a database connection."""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        serializer = TestConnectionSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        data = serializer.validated_data
        db_type = data['db_type']
        host = data['host']
        port = data['port']
        database_name = data['database_name']
        username = data.get('username', '')
        password = data.get('password', '')
        
        try:
            if db_type == 'mongodb':
                success, message, info = self._test_mongodb(
                    host, port, database_name, username, password
                )
            else:
                success, message, info = self._test_sql(
                    db_type, host, port, database_name, username, password
                )
            
            db_logger.log_connection(
                request.user.id, db_type, host, database_name,
                success=success, error=None if success else message
            )
            
            if success:
                return Response({
                    'success': True,
                    'message': message,
                    'info': info
                })
            else:
                return Response({
                    'success': False,
                    'message': message
                }, status=status.HTTP_400_BAD_REQUEST)
                
        except Exception as e:
            logger.error(f"Connection test failed: {str(e)}")
            db_logger.log_connection(
                request.user.id, db_type, host, database_name,
                success=False, error=str(e)
            )
            return Response({
                'success': False,
                'message': f'Connection failed: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)
    
    def _test_sql(self, db_type, host, port, database_name, username, password):
        """Test SQL database connection."""
        if db_type == 'postgresql':
            conn_string = f"postgresql://{username}:{password}@{host}:{port}/{database_name}"
        elif db_type == 'mysql':
            conn_string = f"mysql+pymysql://{username}:{password}@{host}:{port}/{database_name}"
        else:
            return False, f"Unsupported database type: {db_type}", {}
        
        engine = create_engine(conn_string, connect_args={'connect_timeout': 10})
        
        with engine.connect() as conn:
            # Test query
            result = conn.execute(text("SELECT 1"))
            result.fetchone()
            
            # Get database info
            if db_type == 'postgresql':
                version_result = conn.execute(text("SELECT version()"))
                version = version_result.fetchone()[0]
                
                tables_result = conn.execute(text(
                    "SELECT table_name FROM information_schema.tables "
                    "WHERE table_schema = 'public' LIMIT 10"
                ))
                tables = [row[0] for row in tables_result.fetchall()]
            else:
                version_result = conn.execute(text("SELECT VERSION()"))
                version = version_result.fetchone()[0]
                
                tables_result = conn.execute(text("SHOW TABLES"))
                tables = [row[0] for row in tables_result.fetchall()][:10]
        
        engine.dispose()
        
        return True, "Connection successful", {
            'version': version,
            'tables': tables,
            'table_count': len(tables)
        }
    
    def _test_mongodb(self, host, port, database_name, username, password):
        """Test MongoDB connection."""
        if username and password:
            conn_string = f"mongodb://{username}:{password}@{host}:{port}/"
        else:
            conn_string = f"mongodb://{host}:{port}/"
        
        client = MongoClient(conn_string, serverSelectionTimeoutMS=10000)
        
        # Test connection
        client.admin.command('ping')
        
        # Get database info
        db = client[database_name]
        collections = db.list_collection_names()[:10]
        
        # Get server info
        server_info = client.server_info()
        version = server_info.get('version', 'Unknown')
        
        client.close()
        
        return True, "Connection successful", {
            'version': version,
            'collections': collections,
            'collection_count': len(collections)
        }
