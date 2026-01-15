"""
API URL configuration.
"""

from django.urls import path
from .views import QueryView, HealthCheckView, CSVUploadView

urlpatterns = [
    path('health/', HealthCheckView.as_view(), name='health_check'),
    path('query/', QueryView.as_view(), name='query'),
    path('upload-csv/', CSVUploadView.as_view(), name='upload_csv'),
]
