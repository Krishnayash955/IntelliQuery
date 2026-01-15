# api/models.py
"""
Database models for IntelliQuery.

Models:
- UserProfile: Extended user profile with preferences
- DatabaseConnection: User's saved database connections (PostgreSQL/MongoDB)
- ChatSession: Chat session for organizing conversations
- ChatMessage: Individual messages in a chat session
- QueryHistory: History of all queries executed by users
"""

from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
import uuid


class UserProfile(models.Model):
    """Extended user profile with additional settings."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    default_db_type = models.CharField(
        max_length=20,
        choices=[('postgresql', 'PostgreSQL'), ('mongodb', 'MongoDB')],
        default='postgresql'
    )
    theme = models.CharField(max_length=20, default='light')
    
    def __str__(self):
        return f"Profile: {self.user.username}"


class DatabaseConnection(models.Model):
    """User's saved database connections."""
    
    DB_TYPE_CHOICES = [
        ('postgresql', 'PostgreSQL'),
        ('mysql', 'MySQL'),
        ('mongodb', 'MongoDB'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='db_connections')
    name = models.CharField(max_length=100, help_text="Friendly name for this connection")
    db_type = models.CharField(max_length=20, choices=DB_TYPE_CHOICES)
    
    # Connection details
    host = models.CharField(max_length=255)
    port = models.IntegerField()
    database_name = models.CharField(max_length=255)
    username = models.CharField(max_length=255, blank=True)
    password = models.CharField(max_length=255, blank=True)  # Consider encryption in production
    
    # Additional options (JSON field for flexibility)
    options = models.JSONField(default=dict, blank=True)
    
    # Metadata
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_used_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-last_used_at', '-created_at']
        unique_together = ['user', 'name']
    
    def __str__(self):
        return f"{self.name} ({self.db_type}) - {self.user.username}"
    
    def get_connection_string(self):
        """Generate connection string based on db_type."""
        if self.db_type == 'postgresql':
            return f"postgresql://{self.username}:{self.password}@{self.host}:{self.port}/{self.database_name}"
        elif self.db_type == 'mysql':
            return f"mysql+pymysql://{self.username}:{self.password}@{self.host}:{self.port}/{self.database_name}"
        elif self.db_type == 'mongodb':
            if self.username and self.password:
                return f"mongodb://{self.username}:{self.password}@{self.host}:{self.port}/{self.database_name}"
            return f"mongodb://{self.host}:{self.port}/{self.database_name}"
        return None


class ChatSession(models.Model):
    """Chat session for organizing conversations."""
    
    SESSION_TYPE_CHOICES = [
        ('sql', 'SQL Queries'),
        ('mongodb', 'MongoDB Queries'),
        ('csv', 'CSV Analysis'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='chat_sessions')
    title = models.CharField(max_length=255, default="New Chat")
    session_type = models.CharField(max_length=20, choices=SESSION_TYPE_CHOICES, default='sql')
    
    # Link to database connection (optional)
    db_connection = models.ForeignKey(
        DatabaseConnection, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='chat_sessions'
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_archived = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['-updated_at']
    
    def __str__(self):
        return f"{self.title} - {self.user.username}"


class ChatMessage(models.Model):
    """Individual messages in a chat session."""
    
    ROLE_CHOICES = [
        ('user', 'User'),
        ('assistant', 'Assistant'),
        ('system', 'System'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(ChatSession, on_delete=models.CASCADE, related_name='messages')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    content = models.TextField()
    
    # Store generated code/query separately
    generated_code = models.TextField(blank=True, null=True)
    code_language = models.CharField(max_length=20, blank=True, null=True)  # sql, javascript, python
    
    # Store any result data
    result_data = models.JSONField(default=dict, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    tokens_used = models.IntegerField(default=0)
    
    class Meta:
        ordering = ['created_at']
    
    def __str__(self):
        return f"{self.role}: {self.content[:50]}..."


class QueryHistory(models.Model):
    """History of all queries executed by users."""
    
    QUERY_TYPE_CHOICES = [
        ('sql_generation', 'SQL Generation'),
        ('sql_analysis', 'SQL Analysis'),
        ('mongo_generation', 'MongoDB Generation'),
        ('mongo_analysis', 'MongoDB Analysis'),
        ('csv_analysis', 'CSV Analysis'),
    ]
    
    STATUS_CHOICES = [
        ('success', 'Success'),
        ('error', 'Error'),
        ('pending', 'Pending'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='query_history')
    session = models.ForeignKey(
        ChatSession, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='queries'
    )
    db_connection = models.ForeignKey(
        DatabaseConnection,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='queries'
    )
    
    # Query details
    query_type = models.CharField(max_length=30, choices=QUERY_TYPE_CHOICES)
    input_text = models.TextField(help_text="Original user input")
    generated_query = models.TextField(blank=True, null=True)
    
    # Result
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    result_summary = models.TextField(blank=True, null=True)
    error_message = models.TextField(blank=True, null=True)
    
    # Performance metrics
    execution_time_ms = models.IntegerField(null=True, blank=True)
    tokens_used = models.IntegerField(default=0)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = "Query histories"
    
    def __str__(self):
        return f"{self.query_type}: {self.input_text[:50]}..."


class LoginHistory(models.Model):
    """Track user login history."""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='login_history')
    
    # Login details
    login_time = models.DateTimeField(auto_now_add=True)
    logout_time = models.DateTimeField(null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True, null=True)
    
    # Session tracking
    session_key = models.CharField(max_length=40, blank=True, null=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['-login_time']
        verbose_name_plural = "Login histories"
    
    def __str__(self):
        return f"{self.user.username} - {self.login_time}"
