from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import GameViewSet, TicketViewSet, WinnerViewSet, GiftViewSet

router = DefaultRouter()
router.register(r'games', GameViewSet, basename='game')
router.register(r'tickets', TicketViewSet, basename='ticket')
router.register(r'winners', WinnerViewSet, basename='winner')
router.register(r'gifts', GiftViewSet, basename='gift')

urlpatterns = [
    path('', include(router.urls)),

]
