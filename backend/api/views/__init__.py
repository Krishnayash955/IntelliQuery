# api/views/__init__.py
"""
Views package for IntelliQuery API.
"""

from .auth_views import (
    RegisterView,
    LoginView,
    LogoutView,
    UserProfileView,
    ChangePasswordView,
    LoginHistoryView,
)

from .db_views import (
    DatabaseConnectionListCreateView,
    DatabaseConnectionDetailView,
    TestConnectionView,
)

from .chat_views import (
    ChatSessionListCreateView,
    ChatSessionDetailView,
    ChatMessageListView,
    ClearChatView,
)

from .query_views import (
    HealthCheckView,
    SQLQueryView,
    MongoQueryView,
    CSVUploadView,
    CSVAnalysisView,
    QueryHistoryView,
)

__all__ = [
    # Auth
    'RegisterView',
    'LoginView',
    'LogoutView',
    'UserProfileView',
    'ChangePasswordView',
    'LoginHistoryView',
    # Database
    'DatabaseConnectionListCreateView',
    'DatabaseConnectionDetailView',
    'TestConnectionView',
    # Chat
    'ChatSessionListCreateView',
    'ChatSessionDetailView',
    'ChatMessageListView',
    'ClearChatView',
    # Query
    'HealthCheckView',
    'SQLQueryView',
    'MongoQueryView',
    'CSVUploadView',
    'CSVAnalysisView',
    'QueryHistoryView',
]
