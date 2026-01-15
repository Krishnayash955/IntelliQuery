# api/views/chat_views.py
"""
Chat session and message views.
"""

import logging
from rest_framework import status, generics
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from ..models import ChatSession, ChatMessage
from ..serializers import (
    ChatSessionSerializer,
    ChatSessionListSerializer,
    ChatSessionCreateSerializer,
    ChatMessageSerializer,
)
from ..logging_config import get_logger

logger = get_logger(__name__)


class ChatSessionListCreateView(generics.ListCreateAPIView):
    """List and create chat sessions."""
    permission_classes = [IsAuthenticated]
    
    def get_serializer_class(self):
        if self.request.method == 'POST':
            return ChatSessionCreateSerializer
        return ChatSessionListSerializer
    
    def get_queryset(self):
        queryset = ChatSession.objects.filter(user=self.request.user)
        
        # Filter by session_type if provided
        session_type = self.request.query_params.get('type')
        if session_type:
            queryset = queryset.filter(session_type=session_type)
        
        # Filter by archived status
        archived = self.request.query_params.get('archived')
        if archived is not None:
            queryset = queryset.filter(is_archived=archived.lower() == 'true')
        else:
            queryset = queryset.filter(is_archived=False)
        
        return queryset
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        
        if serializer.is_valid():
            session = serializer.save()
            logger.info(
                f"Chat session created: user={request.user.username}, "
                f"session_id={session.id}, type={session.session_type}"
            )
            return Response(
                ChatSessionSerializer(session).data,
                status=status.HTTP_201_CREATED
            )
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ChatSessionDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Get, update, or delete a chat session."""
    permission_classes = [IsAuthenticated]
    serializer_class = ChatSessionSerializer
    lookup_field = 'id'
    
    def get_queryset(self):
        return ChatSession.objects.filter(user=self.request.user)
    
    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        
        # Only allow updating title and is_archived
        data = {}
        if 'title' in request.data:
            data['title'] = request.data['title']
        if 'is_archived' in request.data:
            data['is_archived'] = request.data['is_archived']
        
        serializer = ChatSessionCreateSerializer(instance, data=data, partial=True)
        
        if serializer.is_valid():
            serializer.save()
            logger.info(f"Chat session updated: session_id={instance.id}")
            return Response(ChatSessionSerializer(instance).data)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        # Soft delete by archiving
        instance.is_archived = True
        instance.save()
        logger.info(f"Chat session archived: session_id={instance.id}")
        return Response(status=status.HTTP_204_NO_CONTENT)


class ChatMessageListView(generics.ListAPIView):
    """List messages for a chat session."""
    permission_classes = [IsAuthenticated]
    serializer_class = ChatMessageSerializer
    
    def get_queryset(self):
        session_id = self.kwargs.get('session_id')
        return ChatMessage.objects.filter(
            session_id=session_id,
            session__user=self.request.user
        )


class ClearChatView(APIView):
    """Clear all messages in a chat session."""
    permission_classes = [IsAuthenticated]
    
    def delete(self, request, session_id):
        try:
            session = ChatSession.objects.get(id=session_id, user=request.user)
            message_count = session.messages.count()
            session.messages.all().delete()
            logger.info(
                f"Chat cleared: session_id={session_id}, "
                f"messages_deleted={message_count}"
            )
            return Response({
                'message': f'Cleared {message_count} messages'
            })
        except ChatSession.DoesNotExist:
            return Response(
                {'error': 'Session not found'},
                status=status.HTTP_404_NOT_FOUND
            )
