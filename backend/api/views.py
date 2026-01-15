"""
API Views for IntelliQuery.
"""

import io
import json
import base64
from typing import Any, Dict, Optional

import pandas as pd
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend
import matplotlib.pyplot as plt

from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser

from .services.router import Router
from .services.sql_engine import handle_sql
from .services.csv_agent import analyze_csv
from .services.mongo_agent import handle_mongo, handle_mongo_with_csv


class HealthCheckView(APIView):
    """Health check endpoint."""

    def get(self, request):
        return Response({'status': 'healthy', 'message': 'IntelliQuery API is running'})


class CSVUploadView(APIView):
    """Handle CSV file uploads."""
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
            # Store CSV data in session or return preview
            preview = df.head(10).to_dict('records')
            columns = list(df.columns)
            
            return Response({
                'success': True,
                'preview': preview,
                'columns': columns,
                'rows': len(df),
                'data': df.to_dict('records')  # Full data for processing
            })
        except Exception as e:
            return Response(
                {'error': f'Failed to parse CSV: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST
            )


class QueryView(APIView):
    """Main query endpoint - processes SQL, MongoDB, and CSV queries."""
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.router = Router()

    def post(self, request):
        user_msg = request.data.get('query', '').strip()
        csv_data = request.data.get('csv_data')  # List of dict records

        if not user_msg:
            return Response(
                {'error': 'No query provided'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            # Convert CSV data to DataFrame if provided
            df = None
            if csv_data:
                df = pd.DataFrame(csv_data)

            # Process the query
            result, meta = self._process(user_msg, df)

            # Format response
            response_data = self._format_response(result, meta)
            return Response(response_data)

        except Exception as e:
            return Response(
                {'error': f'Query processing failed: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def _process(self, user_msg: str, df: Optional[pd.DataFrame] = None) -> tuple:
        """
        Process user query and return result.
        """
        mode = self.router.classify(user_msg)

        # CSV MODE
        if mode == "CSV":
            if df is None:
                return {"error": "No CSV uploaded but CSV-related request was made."}, "No CSV provided."
            result_dict, code = analyze_csv(df, user_msg)
            return result_dict, code

        # MONGO MODE
        if mode == "MONGO":
            if df is not None:
                documents = df.to_dict('records')
                mongo_info = handle_mongo_with_csv(user_msg, documents)
            else:
                mongo_info = handle_mongo(user_msg)
            meta_query = mongo_info.get("generated_query") or mongo_info.get("original_input") or ""
            return mongo_info, meta_query

        # SQL MODE
        sql_info = handle_sql(user_msg)
        meta_sql = sql_info.get("generated_sql") or sql_info.get("original_input") or ""
        return sql_info, meta_sql

    def _format_response(self, result: Dict[str, Any], meta: str) -> Dict[str, Any]:
        """Format the result for JSON response."""
        response = {
            'meta': meta,
        }

        if isinstance(result, dict):
            # Handle SQL result
            if result.get("type") == "sql":
                response['type'] = 'sql'
                response['mode'] = result.get('mode')
                response['tables'] = result.get('tables', [])
                response['schemas'] = result.get('schemas', '')
                response['generated_sql'] = result.get('generated_sql', '')
                response['analysis'] = result.get('analysis', '')
                response['original_input'] = result.get('original_input', '')

            # Handle MongoDB result
            elif result.get("type") == "mongo":
                response['type'] = 'mongo'
                response['mode'] = result.get('mode')
                response['collections'] = result.get('collections', [])
                response['generated_query'] = result.get('generated_query', '')
                response['analysis'] = result.get('analysis', '')
                response['original_input'] = result.get('original_input', '')
                response['virtual_collections'] = result.get('virtual_collections', {})

            # Handle CSV result with figures
            elif "figures" in result or "error" in result:
                response['type'] = 'csv'
                
                if result.get("error"):
                    response['error'] = result['error']

                # Convert matplotlib figures to base64 images
                figures_base64 = []
                for fig in result.get("figures", []):
                    if hasattr(fig, "savefig"):
                        buf = io.BytesIO()
                        fig.savefig(buf, format='png', bbox_inches='tight', dpi=100)
                        buf.seek(0)
                        img_base64 = base64.b64encode(buf.read()).decode('utf-8')
                        figures_base64.append(img_base64)
                        plt.close(fig)

                response['figures'] = figures_base64
                
                # Handle result data
                result_data = result.get("result")
                if result_data is not None:
                    if isinstance(result_data, pd.DataFrame):
                        response['result'] = result_data.to_dict('records')
                    else:
                        response['result'] = result_data
            else:
                response['data'] = result
        else:
            response['data'] = str(result)

        return response
