"""
API URL configuration.
"""

from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    # Auth views
    RegisterView,
    LoginView,
    LogoutView,
    UserProfileView,
    ChangePasswordView,
    LoginHistoryView,
    
    # Database views
    DatabaseConnectionListCreateView,
    DatabaseConnectionDetailView,
    TestConnectionView,
    
    # Chat views
    ChatSessionListCreateView,
    ChatSessionDetailView,
    ChatMessageListView,
    ClearChatView,
    
    # Query views
    HealthCheckView,
    SQLQueryView,
    MongoQueryView,
    CSVUploadView,
    CSVAnalysisView,
    QueryHistoryView,
)


urlpatterns = [
    # Health check
    path('health/', HealthCheckView.as_view(), name='health_check'),
    
    # Authentication endpoints
    path('auth/register/', RegisterView.as_view(), name='register'),
    path('auth/login/', LoginView.as_view(), name='login'),
    path('auth/logout/', LogoutView.as_view(), name='logout'),
    path('auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('auth/profile/', UserProfileView.as_view(), name='profile'),
    path('auth/change-password/', ChangePasswordView.as_view(), name='change_password'),
    path('auth/login-history/', LoginHistoryView.as_view(), name='login_history'),
    
    # Database connection endpoints
    path('connections/', DatabaseConnectionListCreateView.as_view(), name='connection_list'),
    path('connections/<uuid:pk>/', DatabaseConnectionDetailView.as_view(), name='connection_detail'),
    path('connections/test/', TestConnectionView.as_view(), name='connection_test'),
    
    # Chat session endpoints
    path('chat/sessions/', ChatSessionListCreateView.as_view(), name='chat_sessions'),
    path('chat/sessions/<uuid:pk>/', ChatSessionDetailView.as_view(), name='chat_session_detail'),
    path('chat/sessions/<uuid:pk>/messages/', ChatMessageListView.as_view(), name='chat_messages'),
    path('chat/sessions/<uuid:pk>/clear/', ClearChatView.as_view(), name='chat_clear'),
    
    # Query endpoints
    path('query/sql/', SQLQueryView.as_view(), name='sql_query'),
    path('query/mongo/', MongoQueryView.as_view(), name='mongo_query'),
    path('query/csv/upload/', CSVUploadView.as_view(), name='csv_upload'),
    path('query/csv/analyze/', CSVAnalysisView.as_view(), name='csv_analyze'),
    path('query/history/', QueryHistoryView.as_view(), name='query_history'),
]
