from rest_framework import status
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView, TokenVerifyView
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from django.contrib.auth import authenticate, update_session_auth_hash
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from .models import CustomUser
from .serializers import CustomUserSerializer


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        username = attrs.get('username')
        password = attrs.get('password')

        # Try to authenticate with username first
        user = authenticate(username=username, password=password)

        # If not found, try with phone number
        if not user:
            try:
                user_obj = CustomUser.objects.get(phone_number=username)
                user = authenticate(username=user_obj.username, password=password)
            except CustomUser.DoesNotExist:
                pass

        if user:
            # Set the username to the authenticated user's username for token generation
            attrs['username'] = user.username
            data = super().validate(attrs)
            # Add role to response
            data['role'] = user.role
            return data
        else:
            raise ValidationError({'error': 'Invalid credentials'})


class CustomTokenObtainPairView(TokenObtainPairView):
    """
    Custom JWT token obtain view that allows login with username or phone number.
    """
    serializer_class = CustomTokenObtainPairSerializer
    permission_classes = [AllowAny]


class TokenRefreshView(TokenRefreshView):
    """
    Refresh JWT access token using refresh token.
    """
    permission_classes = [AllowAny]


class TokenVerifyView(TokenVerifyView):
    """
    Verify JWT token validity.
    """
    permission_classes = [AllowAny]


class LogoutView(APIView):
    """
    Logout view - blacklist the refresh token (requires additional setup for blacklisting).
    For now, just return success as client should delete tokens.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        # In a production app, you'd blacklist the refresh token here
        return Response({'message': 'Successfully logged out'}, status=status.HTTP_200_OK)


class ChangePasswordView(APIView):
    """
    Change user password.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        old_password = request.data.get('old_password')
        new_password = request.data.get('new_password')

        if not user.check_password(old_password):
            return Response({'error': 'Old password is incorrect'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            validate_password(new_password, user)
        except ValidationError as e:
            return Response({'error': e.messages}, status=status.HTTP_400_BAD_REQUEST)

        user.set_password(new_password)
        user.save()
        update_session_auth_hash(request, user)  # Keep user logged in if using session auth

        return Response({'message': 'Password changed successfully'}, status=status.HTTP_200_OK)


class ProfileView(APIView):
    """
    Get and update user profile.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = CustomUserSerializer(request.user)
        return Response(serializer.data)

    def put(self, request):
        serializer = CustomUserSerializer(request.user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class RegisterView(APIView):
    """
    Register new user (admin/supervisor only for creating users).
    """
    permission_classes = [AllowAny]  # Allow anyone to register

    def post(self, request):
        serializer = CustomUserSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
