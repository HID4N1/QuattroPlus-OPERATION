from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.contrib.auth.decorators import permission_required
from django.utils.decorators import method_decorator
from .models import Quota, DailyActivePOS
from .utils import get_current_status, redistribute_quotas, get_campaign_projection, manual_redistribute, adjust_day_quota, get_active_pos_for_day
from users.permessions import IsAdminOrSupervisor  # Assuming this exists

class QuotaViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated, IsAdminOrSupervisor]

    @action(detail=False, methods=['get'])
    def current_status(self, request):
        """GET /api/quotas/current-status/?pos=1 - Real-time quota states, optionally per POS"""
        pos_id = request.query_params.get('pos')
        status_data = get_current_status(pos_id)
        return Response(status_data)

    @action(detail=False, methods=['post'])
    def redistribute(self, request):
        """POST /api/quotas/redistribute/ - Manual redistribution"""
        redistribute_quotas()
        return Response({'message': 'Redistribution successful'})

    @action(detail=False, methods=['get'])
    def campaign_projection(self, request):
        """GET /api/quotas/campaign-projection/?pos=1 - Updated 12-day forecast, optionally per POS"""
        pos_id = request.query_params.get('pos')
        projection = get_campaign_projection(pos_id)
        return Response(projection)

    @action(detail=False, methods=['patch'], url_path='day/(?P<day>[0-9]+)/adjust')
    def adjust(self, request, day=None):
        """PATCH /api/quotas/day/{day}/adjust/?pos=1 - Manual day adjustment, optionally per POS"""
        try:
            day = int(day)
            new_target = request.data.get('target_winners')
            pos_id = request.query_params.get('pos')
            if not new_target:
                return Response({'error': 'target_winners required'}, status=status.HTTP_400_BAD_REQUEST)
            adjust_day_quota(day, new_target, pos_id)
            pos_str = f" for POS {pos_id}" if pos_id else ""
            return Response({'message': f'Day {day} adjusted to {new_target}{pos_str}'})
        except (ValueError, Quota.DoesNotExist):
            return Response({'error': 'Invalid day or POS'}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'])
    def auto_redistribute(self, request):
        """POST /api/quotas/auto-redistribute/ - Trigger automatic redistribution"""
        redistribute_quotas()
        return Response({'message': 'Automatic redistribution completed'})

    @action(detail=False, methods=['get'], url_path='active-pos/(?P<day>[0-9]+)')
    def get_active_pos(self, request, day=None):
        """GET /api/quotas/active-pos/{day}/ - Get active POS for a day"""
        try:
            day = int(day)
            active_pos = get_active_pos_for_day(day)
            data = [{'id': ap.pos.id, 'name': ap.pos.name} for ap in active_pos]
            return Response(data)
        except ValueError:
            return Response({'error': 'Invalid day'}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'], url_path='active-pos/(?P<day>[0-9]+)')
    def set_active_pos(self, request, day=None):
        """POST /api/quotas/active-pos/{day}/ - Set active POS for a day (expects list of pos_ids)"""
        try:
            day = int(day)
            pos_ids = request.data.get('pos_ids', [])
            if not isinstance(pos_ids, list):
                return Response({'error': 'pos_ids must be a list'}, status=status.HTTP_400_BAD_REQUEST)
            # Clear existing
            DailyActivePOS.objects.filter(day=day).delete()
            # Add new
            for pos_id in pos_ids:
                DailyActivePOS.objects.create(day=day, pos_id=pos_id)
            return Response({'message': f'Active POS set for day {day}'})
        except (ValueError, Exception) as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['get'], url_path='day/(?P<day>[0-9]+)/distribution')
    def distribution(self, request, day=None):
        """GET /api/quotas/day/{day}/distribution/ - Get winner distribution for active POS on a day by ranges A, B, C"""
        try:
            day = int(day)
            active_pos = DailyActivePOS.objects.filter(day=day).select_related('pos')
            distribution = []
            total_a = 0
            total_b = 0
            total_c = 0
            for ap in active_pos:
                quota = Quota.objects.filter(day=day, pos=ap.pos).first()
                if quota:
                    quota.update_actual_winners()  # Ensure actuals are up to date
                    a = quota.actual_a
                    b = quota.actual_b
                    c = quota.actual_c
                    distribution.append({
                        'pos_id': ap.pos.id,
                        'pos_name': ap.pos.name,
                        'a': a,
                        'b': b,
                        'c': c
                    })
                    total_a += a
                    total_b += b
                    total_c += c
                else:
                    # If no quota, assume 0
                    distribution.append({
                        'pos_id': ap.pos.id,
                        'pos_name': ap.pos.name,
                        'a': 0,
                        'b': 0,
                        'c': 0
                    })
            # Add totals
            distribution.append({
                'total_a': total_a,
                'total_b': total_b,
                'total_c': total_c,
                'total_winners': total_a + total_b + total_c
            })
            return Response(distribution)
        except ValueError:
            return Response({'error': 'Invalid day'}, status=status.HTTP_400_BAD_REQUEST)
