# api/views/query_views.py
"""
Query processing views for SQL, MongoDB, and CSV.
"""

import io
import time
import base64
import logging
from typing import Any, Dict, Optional

import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from django.utils import timezone
from rest_framework import status, generics
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from sqlalchemy import create_engine, text

from ..models import (
    DatabaseConnection, 
    ChatSession, 
    ChatMessage, 
    QueryHistory
)
from ..serializers import QueryRequestSerializer, QueryHistorySerializer
from ..services.router import Router
from ..services.sql_engine import handle_sql
from ..services.mongo_agent import handle_mongo, handle_mongo_with_csv
from ..services.csv_agent import analyze_csv
from ..services.dynamic_db import DynamicDatabaseManager
from ..logging_config import query_logger, db_logger, get_logger

logger = get_logger(__name__)


class HealthCheckView(APIView):
    """Health check endpoint."""
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({
            'status': 'healthy',
            'message': 'IntelliQuery API is running',
            'version': '2.0.0'
        })


class CSVUploadView(APIView):
    """Handle CSV file uploads."""
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        if 'file' not in request.FILES:
            return Response(
                {'error': 'No file provided'},
                status=status.HTTP_400_BAD_REQUEST
            )

        csv_file = request.FILES['file']
        try:
            df = pd.read_csv(csv_file)
            preview = df.head(10).to_dict('records')
            columns = list(df.columns)
            
            logger.info(
                f"CSV uploaded: user={request.user.username}, "
                f"rows={len(df)}, columns={len(columns)}"
            )
            
            return Response({
                'success': True,
                'preview': preview,
                'columns': columns,
                'rows': len(df),
                'data': df.to_dict('records')
            })
        except Exception as e:
            logger.error(f"CSV upload failed: {str(e)}")
            return Response(
                {'error': f'Failed to parse CSV: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST
            )


class SQLQueryView(APIView):
    """SQL query generation and analysis endpoint."""
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.router = Router()
        self.db_manager = DynamicDatabaseManager()

    def post(self, request):
        serializer = QueryRequestSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        user_query = serializer.validated_data['query']
        session_id = serializer.validated_data.get('session_id')
        connection_id = serializer.validated_data.get('connection_id')
        
        start_time = time.time()
        
        try:
            # Get database connection if specified
            db_connection = None
            engine = None
            
            if connection_id:
                try:
                    db_connection = DatabaseConnection.objects.get(
                        id=connection_id,
                        user=request.user,
                        is_active=True
                    )
                    engine = self.db_manager.get_sql_engine(db_connection)
                    db_connection.last_used_at = timezone.now()
                    db_connection.save()
                except DatabaseConnection.DoesNotExist:
                    return Response(
                        {'error': 'Database connection not found'},
                        status=status.HTTP_404_NOT_FOUND
                    )
            
            # Process SQL query
            result = handle_sql(user_query, engine=engine)
            
            execution_time = int((time.time() - start_time) * 1000)
            
            # Auto-create or use existing chat session
            session = None
            if session_id:
                try:
                    session = ChatSession.objects.get(id=session_id, user=request.user)
                except ChatSession.DoesNotExist:
                    pass
            
            # If no session, create one automatically
            if not session:
                # Generate title from first query (max 50 chars)
                title = user_query[:50].strip()
                if len(user_query) > 50:
                    title += '...'
                
                session = ChatSession.objects.create(
                    user=request.user,
                    title=title,
                    session_type='sql',
                    db_connection=db_connection
                )
                logger.info(f"Auto-created chat session: {session.id} with title: {title}")
            
            # Save user message
            ChatMessage.objects.create(
                session=session,
                role='user',
                content=user_query
            )
            
            # Save assistant response
            ChatMessage.objects.create(
                session=session,
                role='assistant',
                content=result.get('analysis') or 'Query processed successfully',
                generated_code=result.get('generated_sql'),
                code_language='sql',
                result_data=result
            )
            
            session.updated_at = timezone.now()
            session.save()
            
            # Save to query history
            QueryHistory.objects.create(
                user=request.user,
                session=session,
                db_connection=db_connection,
                query_type='sql_generation' if result.get('mode') == 'generation' else 'sql_analysis',
                input_text=user_query,
                generated_query=result.get('generated_sql'),
                status='success',
                result_summary=result.get('analysis', '')[:500] if result.get('analysis') else None,
                execution_time_ms=execution_time
            )
            
            query_logger.log_query(
                request.user.id,
                'sql',
                user_query,
                result.get('generated_sql'),
                'success',
                execution_time
            )
            
            logger.info(
                f"SQL query processed: user={request.user.username}, "
                f"mode={result.get('mode')}, time_ms={execution_time}"
            )
            
            response_data = self._format_response(result)
            response_data['execution_time_ms'] = execution_time
            response_data['session_id'] = session.id if session else None
            
            return Response(response_data)
            
        except Exception as e:
            execution_time = int((time.time() - start_time) * 1000)
            
            QueryHistory.objects.create(
                user=request.user,
                query_type='sql_generation',
                input_text=user_query,
                status='error',
                error_message=str(e),
                execution_time_ms=execution_time
            )
            
            query_logger.log_query(
                request.user.id, 'sql', user_query,
                status='error', error=str(e)
            )
            
            logger.error(f"SQL query failed: {str(e)}")
            
            return Response(
                {'error': f'Query processing failed: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def _format_response(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """Format SQL result for response."""
        response = {
            'type': 'sql',
            'mode': result.get('mode'),
            'tables': result.get('tables', []),
            'schemas': result.get('schemas', ''),
            'generated_sql': result.get('generated_sql', ''),
            'analysis': result.get('analysis', ''),
            'original_input': result.get('original_input', ''),
        }
        
        # Add execution results if present
        if 'execution_result' in result:
            response['execution_result'] = result['execution_result']
        if 'columns' in result:
            response['columns'] = result['columns']
        if 'row_count' in result:
            response['row_count'] = result['row_count']
        if 'affected_rows' in result:
            response['affected_rows'] = result['affected_rows']
        
        # Add optimization info if present
        if 'optimization' in result:
            response['optimization'] = result['optimization']
        
        # Add advice if present (for recommendation/optimization requests)
        if 'advice' in result:
            response['advice'] = result['advice']
        
        # Add error if present
        if 'error' in result:
            response['error'] = result['error']
        
        return response


class MongoQueryView(APIView):
    """MongoDB query generation and analysis endpoint."""
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.db_manager = DynamicDatabaseManager()

    def post(self, request):
        serializer = QueryRequestSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        user_query = serializer.validated_data['query']
        session_id = serializer.validated_data.get('session_id')
        connection_id = serializer.validated_data.get('connection_id')
        csv_data = serializer.validated_data.get('csv_data')
        
        start_time = time.time()
        
        try:
            # Get database connection if specified
            db_connection = None
            mongo_db = None
            
            if connection_id:
                try:
                    db_connection = DatabaseConnection.objects.get(
                        id=connection_id,
                        user=request.user,
                        is_active=True,
                        db_type='mongodb'
                    )
                    mongo_db = self.db_manager.get_mongo_db(db_connection)
                    db_connection.last_used_at = timezone.now()
                    db_connection.save()
                except DatabaseConnection.DoesNotExist:
                    return Response(
                        {'error': 'MongoDB connection not found'},
                        status=status.HTTP_404_NOT_FOUND
                    )
            
            # Process MongoDB query
            if csv_data:
                result = handle_mongo_with_csv(user_query, csv_data, mongo_db=mongo_db)
            else:
                result = handle_mongo(user_query, mongo_db=mongo_db)
            
            execution_time = int((time.time() - start_time) * 1000)
            
            # Auto-create or use existing chat session
            session = None
            if session_id:
                try:
                    session = ChatSession.objects.get(id=session_id, user=request.user)
                except ChatSession.DoesNotExist:
                    pass
            
            # If no session, create one automatically
            if not session:
                # Generate title from first query (max 50 chars)
                title = user_query[:50].strip()
                if len(user_query) > 50:
                    title += '...'
                
                session_type = 'csv' if csv_data else 'mongodb'
                session = ChatSession.objects.create(
                    user=request.user,
                    title=title,
                    session_type=session_type,
                    db_connection=db_connection
                )
                logger.info(f"Auto-created chat session: {session.id} with title: {title}")
            
            # Save messages
            ChatMessage.objects.create(
                session=session,
                role='user',
                content=user_query
            )
            
            ChatMessage.objects.create(
                session=session,
                role='assistant',
                content=result.get('analysis') or 'Query processed successfully',
                generated_code=result.get('generated_query'),
                code_language='javascript',
                result_data=result
            )
            
            session.updated_at = timezone.now()
            session.save()
            
            # Save to query history
            QueryHistory.objects.create(
                user=request.user,
                session=session,
                db_connection=db_connection,
                query_type='mongo_generation' if result.get('mode') == 'generation' else 'mongo_analysis',
                input_text=user_query,
                generated_query=result.get('generated_query'),
                status='success',
                result_summary=result.get('analysis', '')[:500] if result.get('analysis') else None,
                execution_time_ms=execution_time
            )
            
            query_logger.log_query(
                request.user.id,
                'mongodb',
                user_query,
                result.get('generated_query'),
                'success',
                execution_time
            )
            
            logger.info(
                f"MongoDB query processed: user={request.user.username}, "
                f"mode={result.get('mode')}, time_ms={execution_time}"
            )
            
            response_data = self._format_response(result)
            response_data['execution_time_ms'] = execution_time
            response_data['session_id'] = session.id if session else None
            
            return Response(response_data)
            
        except Exception as e:
            execution_time = int((time.time() - start_time) * 1000)
            
            QueryHistory.objects.create(
                user=request.user,
                query_type='mongo_generation',
                input_text=user_query,
                status='error',
                error_message=str(e),
                execution_time_ms=execution_time
            )
            
            query_logger.log_query(
                request.user.id, 'mongodb', user_query,
                status='error', error=str(e)
            )
            
            logger.error(f"MongoDB query failed: {str(e)}")
            
            return Response(
                {'error': f'Query processing failed: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def _format_response(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """Format MongoDB result for response."""
        response = {
            'type': 'mongo',
            'mode': result.get('mode'),
            'collections': result.get('collections', []),
            'generated_query': result.get('generated_query', ''),
            'analysis': result.get('analysis', ''),
            'original_input': result.get('original_input', ''),
            'virtual_collections': result.get('virtual_collections', {}),
        }
        
        # Add execution results if present
        if 'execution_result' in result:
            response['execution_result'] = result['execution_result']
        if 'columns' in result:
            response['columns'] = result['columns']
        if 'row_count' in result:
            response['row_count'] = result['row_count']
        
        # Add advice if present
        if 'advice' in result:
            response['advice'] = result['advice']
        
        # Add error if present
        if 'error' in result:
            response['error'] = result['error']
        
        return response


class CSVAnalysisView(APIView):
    """CSV analysis with charts endpoint."""
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser]

    def post(self, request):
        user_query = request.data.get('query', '').strip()
        csv_data = request.data.get('csv_data')
        session_id = request.data.get('session_id')
        
        if not user_query:
            return Response(
                {'error': 'No query provided'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if not csv_data:
            return Response(
                {'error': 'No CSV data provided'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        start_time = time.time()
        
        try:
            df = pd.DataFrame(csv_data)
            result, code = analyze_csv(df, user_query)
            
            execution_time = int((time.time() - start_time) * 1000)
            
            # Format response
            response_data = {
                'type': 'csv',
                'generated_code': code,
                'execution_time_ms': execution_time
            }
            
            if result.get('error'):
                response_data['error'] = result['error']
            
            # Convert figures to base64
            figures_base64 = []
            for fig in result.get('figures', []):
                if hasattr(fig, 'savefig'):
                    buf = io.BytesIO()
                    fig.savefig(buf, format='png', bbox_inches='tight', dpi=100)
                    buf.seek(0)
                    img_base64 = base64.b64encode(buf.read()).decode('utf-8')
                    figures_base64.append(img_base64)
                    plt.close(fig)
            
            response_data['figures'] = figures_base64
            
            if result.get('result') is not None:
                if isinstance(result['result'], pd.DataFrame):
                    response_data['result'] = result['result'].to_dict('records')
                else:
                    response_data['result'] = result['result']
            
            # Save to history
            QueryHistory.objects.create(
                user=request.user,
                query_type='csv_analysis',
                input_text=user_query,
                generated_query=code,
                status='success' if not result.get('error') else 'error',
                error_message=result.get('error'),
                execution_time_ms=execution_time
            )
            
            logger.info(
                f"CSV analysis completed: user={request.user.username}, "
                f"time_ms={execution_time}, figures={len(figures_base64)}"
            )
            
            return Response(response_data)
            
        except Exception as e:
            logger.error(f"CSV analysis failed: {str(e)}")
            return Response(
                {'error': f'Analysis failed: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class QueryHistoryView(generics.ListAPIView):
    """Get user's query history."""
    permission_classes = [IsAuthenticated]
    serializer_class = QueryHistorySerializer
    
    def get_queryset(self):
        queryset = QueryHistory.objects.filter(user=self.request.user)
        
        # Filter by query_type
        query_type = self.request.query_params.get('type')
        if query_type:
            queryset = queryset.filter(query_type__icontains=query_type)
        
        # Filter by status
        query_status = self.request.query_params.get('status')
        if query_status:
            queryset = queryset.filter(status=query_status)
        
        # Limit results
        limit = self.request.query_params.get('limit', 50)
        try:
            limit = int(limit)
        except ValueError:
            limit = 50
        
        return queryset[:limit]
