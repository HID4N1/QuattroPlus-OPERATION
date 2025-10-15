from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.contrib.auth.decorators import permission_required
from django.utils.decorators import method_decorator
from .models import Quota
from .utils import get_current_status, redistribute_quotas, get_campaign_projection, manual_redistribute, adjust_day_quota
from users.permessions import IsAdminOrSupervisor  # Assuming this exists

class QuotaViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated, IsAdminOrSupervisor]

    @action(detail=False, methods=['get'])
    def current_status(self, request):
        """GET /api/quotas/current-status/ - Real-time quota states"""
        status_data = get_current_status()
        return Response(status_data)

    @action(detail=False, methods=['post'])
    def redistribute(self, request):
        """POST /api/quotas/redistribute/ - Manual redistribution"""
        redistribute_quotas()
        return Response({'message': 'Redistribution successful'})

    @action(detail=False, methods=['get'])
    def campaign_projection(self, request):
        """GET /api/quotas/campaign-projection/ - Updated 12-day forecast"""
        projection = get_campaign_projection()
        return Response(projection)

    @action(detail=False, methods=['patch'], url_path='day/(?P<day>[0-9]+)/adjust')
    def adjust(self, request, day=None):
        """PATCH /api/quotas/day/{day}/adjust/ - Manual day adjustment"""
        try:
            day = int(day)
            new_target = request.data.get('target_winners')
            if not new_target:
                return Response({'error': 'target_winners required'}, status=status.HTTP_400_BAD_REQUEST)
            adjust_day_quota(day, new_target)
            return Response({'message': f'Day {day} adjusted to {new_target}'})
        except (ValueError, Quota.DoesNotExist):
            return Response({'error': 'Invalid day'}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'])
    def auto_redistribute(self, request):
        """POST /api/quotas/auto-redistribute/ - Trigger automatic redistribution"""
        redistribute_quotas()
        return Response({'message': 'Automatic redistribution completed'})
