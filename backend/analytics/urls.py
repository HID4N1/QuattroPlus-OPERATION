from django.urls import path, include
from rest_framework.routers import DefaultRouter

# Placeholder for analytics app URLs
router = DefaultRouter()

urlpatterns = [
    path('', include(router.urls)),
]
