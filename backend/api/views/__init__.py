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
)

from .query_views import (
    HealthCheckView,
    SQLQueryView,
    MongoQueryView,
    CSVUploadView,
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
    # Query
    'HealthCheckView',
    'SQLQueryView',
    'MongoQueryView',
    'CSVUploadView',
    'QueryHistoryView',
]
