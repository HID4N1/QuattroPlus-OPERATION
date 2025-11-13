from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'quotas', views.QuotaViewSet, basename='quota')

urlpatterns = [
    path('', include(router.urls)),
    path('current-status/', views.QuotaViewSet.as_view({'get': 'current_status'}), name='quota-current-status'),
    path('redistribute/', views.QuotaViewSet.as_view({'post': 'redistribute'}), name='quota-redistribute'),
    path('campaign-projection/', views.QuotaViewSet.as_view({'get': 'campaign_projection'}), name='quota-campaign-projection'),
    path('day/<int:day>/adjust/', views.QuotaViewSet.as_view({'patch': 'adjust'}), name='quota-adjust'),
    path('auto-redistribute/', views.QuotaViewSet.as_view({'post': 'auto_redistribute'}), name='quota-auto-redistribute'),
    path('day/<int:day>/distribution/', views.QuotaViewSet.as_view({'get': 'distribution'}), name='quota-distribution'),
]
