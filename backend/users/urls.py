from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import UserViewSet, PointOfSaleViewSet
from .auth_views import (
    CustomTokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
    LogoutView,
    ChangePasswordView,
    ProfileView,
    RegisterView
)

# Create a router and register the ViewSets
router = DefaultRouter()
router.register(r'users', UserViewSet, basename='user')
router.register(r'points-of-sale', PointOfSaleViewSet, basename='pointofsale')

urlpatterns = [
    path('', include(router.urls)),

    # Authentication endpoints
    path('auth/login/', CustomTokenObtainPairView.as_view(), name='user-token-obtain-pair'),
    path('auth/refresh/', TokenRefreshView.as_view(), name='user-token-refresh'),
    path('auth/verify/', TokenVerifyView.as_view(), name='user-token-verify'),
    path('auth/logout/', LogoutView.as_view(), name='user-logout'),
    path('auth/change-password/', ChangePasswordView.as_view(), name='user-change-password'),

    # User profile endpoints
    path('auth/profile/', ProfileView.as_view(), name='user-profile'),
    path('auth/register/', RegisterView.as_view(), name='user-register'),  
]
