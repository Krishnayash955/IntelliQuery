# api/views/auth_views.py
"""
Authentication views for IntelliQuery.
"""

import logging
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.utils import timezone
from rest_framework import status, generics
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework_simplejwt.tokens import RefreshToken

from ..models import UserProfile, LoginHistory
from ..serializers import (
    UserSerializer, 
    UserProfileSerializer,
    RegisterSerializer, 
    LoginSerializer,
    ChangePasswordSerializer,
    LoginHistorySerializer
)
from ..logging_config import auth_logger, get_logger

logger = get_logger(__name__)


def get_client_ip(request):
    """Extract client IP from request."""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def get_tokens_for_user(user):
    """Generate JWT tokens for a user."""
    refresh = RefreshToken.for_user(user)
    return {
        'refresh': str(refresh),
        'access': str(refresh.access_token),
    }


class RegisterView(generics.CreateAPIView):
    """User registration endpoint."""
    queryset = User.objects.all()
    permission_classes = [AllowAny]
    serializer_class = RegisterSerializer
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        
        if serializer.is_valid():
            user = serializer.save()
            tokens = get_tokens_for_user(user)
            
            ip_address = get_client_ip(request)
            auth_logger.log_registration(user.username, user.email, ip_address)
            
            # Create login history entry
            LoginHistory.objects.create(
                user=user,
                ip_address=ip_address,
                user_agent=request.META.get('HTTP_USER_AGENT', ''),
                is_active=True
            )
            
            logger.info(f"New user registered: {user.username}")
            
            return Response({
                'user': UserSerializer(user).data,
                'access': tokens['access'],
                'refresh': tokens['refresh'],
                'message': 'Registration successful'
            }, status=status.HTTP_201_CREATED)
        
        logger.warning(f"Registration failed: {serializer.errors}")
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class LoginView(APIView):
    """User login endpoint."""
    permission_classes = [AllowAny]
    
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        username = serializer.validated_data['username']
        password = serializer.validated_data['password']
        ip_address = get_client_ip(request)
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            if not user.is_active:
                auth_logger.log_login(username, ip_address, success=False)
                return Response(
                    {'error': 'Account is disabled'},
                    status=status.HTTP_403_FORBIDDEN
                )
            
            login(request, user)
            tokens = get_tokens_for_user(user)
            
            # Create login history entry
            LoginHistory.objects.create(
                user=user,
                ip_address=ip_address,
                user_agent=request.META.get('HTTP_USER_AGENT', ''),
                session_key=request.session.session_key,
                is_active=True
            )
            
            auth_logger.log_login(username, ip_address, success=True)
            logger.info(f"User logged in: {username}")
            
            # Get or create profile
            profile, _ = UserProfile.objects.get_or_create(user=user)
            
            return Response({
                'user': UserSerializer(user).data,
                'profile': UserProfileSerializer(profile).data,
                'access': tokens['access'],
                'refresh': tokens['refresh'],
                'message': 'Login successful'
            })
        else:
            auth_logger.log_login(username, ip_address, success=False)
            logger.warning(f"Failed login attempt for user: {username}")
            return Response(
                {'error': 'Invalid credentials'},
                status=status.HTTP_401_UNAUTHORIZED
            )


class LogoutView(APIView):
    """User logout endpoint."""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        ip_address = get_client_ip(request)
        username = request.user.username
        
        # Update login history
        LoginHistory.objects.filter(
            user=request.user,
            is_active=True
        ).update(
            logout_time=timezone.now(),
            is_active=False
        )
        
        # Blacklist the refresh token if provided
        try:
            refresh_token = request.data.get('refresh')
            if refresh_token:
                token = RefreshToken(refresh_token)
                token.blacklist()
        except Exception as e:
            logger.warning(f"Could not blacklist token: {e}")
        
        logout(request)
        auth_logger.log_logout(username, ip_address)
        logger.info(f"User logged out: {username}")
        
        return Response({'message': 'Logout successful'})


class UserProfileView(APIView):
    """Get and update user profile."""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        return Response({
            'user': UserSerializer(request.user).data,
            'profile': UserProfileSerializer(profile).data
        })
    
    def patch(self, request):
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        
        # Update user fields
        user_data = {}
        for field in ['first_name', 'last_name', 'email']:
            if field in request.data:
                user_data[field] = request.data[field]
        
        if user_data:
            for key, value in user_data.items():
                setattr(request.user, key, value)
            request.user.save()
        
        # Update profile fields
        profile_data = {}
        for field in ['default_db_type', 'theme']:
            if field in request.data:
                profile_data[field] = request.data[field]
        
        if profile_data:
            for key, value in profile_data.items():
                setattr(profile, key, value)
            profile.save()
        
        logger.info(f"Profile updated for user: {request.user.username}")
        
        return Response({
            'user': UserSerializer(request.user).data,
            'profile': UserProfileSerializer(profile).data,
            'message': 'Profile updated successfully'
        })


class ChangePasswordView(APIView):
    """Change user password."""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        if not request.user.check_password(serializer.validated_data['old_password']):
            return Response(
                {'error': 'Current password is incorrect'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        request.user.set_password(serializer.validated_data['new_password'])
        request.user.save()
        
        ip_address = get_client_ip(request)
        auth_logger.log_password_change(request.user.username, ip_address)
        logger.info(f"Password changed for user: {request.user.username}")
        
        return Response({'message': 'Password changed successfully'})


class LoginHistoryView(generics.ListAPIView):
    """Get user's login history."""
    permission_classes = [IsAuthenticated]
    serializer_class = LoginHistorySerializer
    
    def get_queryset(self):
        return LoginHistory.objects.filter(user=self.request.user)[:50]
