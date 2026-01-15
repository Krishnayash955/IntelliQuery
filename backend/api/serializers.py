# api/serializers.py
"""
Django REST Framework serializers for IntelliQuery.
"""

from rest_framework import serializers
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from .models import (
    UserProfile, 
    DatabaseConnection, 
    ChatSession, 
    ChatMessage, 
    QueryHistory,
    LoginHistory
)


class UserSerializer(serializers.ModelSerializer):
    """Serializer for User model."""
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'date_joined']
        read_only_fields = ['id', 'date_joined']


class UserProfileSerializer(serializers.ModelSerializer):
    """Serializer for UserProfile model."""
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = UserProfile
        fields = ['user', 'default_db_type', 'theme', 'created_at', 'updated_at']


class RegisterSerializer(serializers.ModelSerializer):
    """Serializer for user registration."""
    email = serializers.EmailField(required=True)
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    password_confirm = serializers.CharField(write_only=True, required=True)
    first_name = serializers.CharField(required=False)
    last_name = serializers.CharField(required=False)

    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'password_confirm', 'first_name', 'last_name']

    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({"password": "Password fields didn't match."})
        
        if User.objects.filter(email=attrs['email']).exists():
            raise serializers.ValidationError({"email": "A user with this email already exists."})
        
        return attrs

    def create(self, validated_data):
        validated_data.pop('password_confirm')
        user = User.objects.create_user(**validated_data)
        UserProfile.objects.create(user=user)
        return user


class LoginSerializer(serializers.Serializer):
    """Serializer for user login."""
    username = serializers.CharField(required=True)
    password = serializers.CharField(required=True, write_only=True)


class ChangePasswordSerializer(serializers.Serializer):
    """Serializer for password change."""
    old_password = serializers.CharField(required=True, write_only=True)
    new_password = serializers.CharField(required=True, write_only=True, validators=[validate_password])


class DatabaseConnectionSerializer(serializers.ModelSerializer):
    """Serializer for DatabaseConnection model."""
    connection_string = serializers.SerializerMethodField()
    
    class Meta:
        model = DatabaseConnection
        fields = [
            'id', 'name', 'db_type', 'host', 'port', 'database_name',
            'username', 'password', 'options', 'is_active', 
            'created_at', 'updated_at', 'last_used_at', 'connection_string'
        ]
        extra_kwargs = {
            'password': {'write_only': True},
        }
    
    def get_connection_string(self, obj):
        # Return masked connection string for security
        if obj.db_type == 'mongodb':
            return f"mongodb://{obj.host}:{obj.port}/{obj.database_name}"
        return f"{obj.db_type}://{obj.username}:****@{obj.host}:{obj.port}/{obj.database_name}"


class DatabaseConnectionCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating DatabaseConnection."""
    
    class Meta:
        model = DatabaseConnection
        fields = [
            'name', 'db_type', 'host', 'port', 'database_name',
            'username', 'password', 'options'
        ]
    
    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)


class ChatMessageSerializer(serializers.ModelSerializer):
    """Serializer for ChatMessage model."""
    
    class Meta:
        model = ChatMessage
        fields = [
            'id', 'role', 'content', 'generated_code', 
            'code_language', 'result_data', 'created_at', 'tokens_used'
        ]
        read_only_fields = ['id', 'created_at']


class ChatSessionSerializer(serializers.ModelSerializer):
    """Serializer for ChatSession model."""
    messages = ChatMessageSerializer(many=True, read_only=True)
    message_count = serializers.SerializerMethodField()
    db_connection_name = serializers.SerializerMethodField()
    
    class Meta:
        model = ChatSession
        fields = [
            'id', 'title', 'session_type', 'db_connection', 
            'db_connection_name', 'created_at', 'updated_at', 
            'is_archived', 'messages', 'message_count'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_message_count(self, obj):
        return obj.messages.count()
    
    def get_db_connection_name(self, obj):
        return obj.db_connection.name if obj.db_connection else None


class ChatSessionListSerializer(serializers.ModelSerializer):
    """Serializer for listing ChatSessions (without messages)."""
    message_count = serializers.SerializerMethodField()
    last_message = serializers.SerializerMethodField()
    db_connection_name = serializers.SerializerMethodField()
    
    class Meta:
        model = ChatSession
        fields = [
            'id', 'title', 'session_type', 'db_connection',
            'db_connection_name', 'created_at', 'updated_at',
            'is_archived', 'message_count', 'last_message'
        ]
    
    def get_message_count(self, obj):
        return obj.messages.count()
    
    def get_last_message(self, obj):
        last = obj.messages.last()
        if last:
            return {
                'content': last.content[:100] + '...' if len(last.content) > 100 else last.content,
                'role': last.role,
                'created_at': last.created_at
            }
        return None
    
    def get_db_connection_name(self, obj):
        return obj.db_connection.name if obj.db_connection else None


class ChatSessionCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating ChatSession."""
    
    class Meta:
        model = ChatSession
        fields = ['title', 'session_type', 'db_connection']
    
    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)


class QueryHistorySerializer(serializers.ModelSerializer):
    """Serializer for QueryHistory model."""
    db_connection_name = serializers.SerializerMethodField()
    
    class Meta:
        model = QueryHistory
        fields = [
            'id', 'query_type', 'input_text', 'generated_query',
            'status', 'result_summary', 'error_message',
            'execution_time_ms', 'tokens_used', 'created_at',
            'db_connection', 'db_connection_name', 'session'
        ]
    
    def get_db_connection_name(self, obj):
        return obj.db_connection.name if obj.db_connection else None


class LoginHistorySerializer(serializers.ModelSerializer):
    """Serializer for LoginHistory model."""
    
    class Meta:
        model = LoginHistory
        fields = [
            'id', 'login_time', 'logout_time', 
            'ip_address', 'is_active'
        ]


class QueryRequestSerializer(serializers.Serializer):
    """Serializer for query requests."""
    query = serializers.CharField(required=True)
    session_id = serializers.UUIDField(required=False, allow_null=True)
    connection_id = serializers.UUIDField(required=False, allow_null=True)
    csv_data = serializers.ListField(
        child=serializers.DictField(),
        required=False,
        allow_null=True
    )


class TestConnectionSerializer(serializers.Serializer):
    """Serializer for testing database connection."""
    db_type = serializers.ChoiceField(choices=['postgresql', 'mysql', 'mongodb'])
    host = serializers.CharField()
    port = serializers.IntegerField()
    database_name = serializers.CharField()
    username = serializers.CharField(required=False, allow_blank=True)
    password = serializers.CharField(required=False, allow_blank=True)
