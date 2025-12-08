from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.contrib.auth.decorators import permission_required
from django.utils.decorators import method_decorator
from .models import Quota, DailyActivePOS
from users.permessions import IsAdminOrSupervisor  # Assuming this exists
from django.utils import timezone
from .utils import get_current_status, redistribute_quotas, get_campaign_projection, adjust_day_quota, get_active_pos_for_day

class QuotaViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated, IsAdminOrSupervisor]

    @action(detail=False, methods=['get'], url_path='list-quotas')
    def list_quotas(self, request):
        """GET /api/quotas/list-quotas/ - List all quotas"""
        quotas = Quota.objects.all().order_by('day')
        data = []
        for quota in quotas:
            data.append({
                'id': quota.id,
                'day': quota.day.isoformat(),
                'target': quota.target,
                'target_a': quota.target_a,
                'target_b': quota.target_b,
                'target_c': quota.target_c,
                'actual': quota.actual,
                'actual_a': quota.actual_a,
                'actual_b': quota.actual_b,
                'actual_c': quota.actual_c,
                'status': quota.status,
                'carry_forward': quota.carry_forward,
                'carry_forward_available': quota.carry_forward_available
            })
        return Response(data)

    @action(detail=False, methods=['post'])
    def create_quota(self, request):
        """POST /api/quotas/create-quota/ - Create a new quota"""
        day = request.data.get('day')
        target = request.data.get('target', 0)
        target_a = request.data.get('target_a', 0)
        target_b = request.data.get('target_b', 0)
        target_c = request.data.get('target_c', 0)

        if not day:
            return Response({'error': 'day is required'}, status=status.HTTP_400_BAD_REQUEST)

        quota, created = Quota.objects.get_or_create(day=day, defaults={
            'target': target,
            'target_a': target_a,
            'target_b': target_b,
            'target_c': target_c
        })
        if not created:
            return Response({'error': 'Quota already exists for this day'}, status=status.HTTP_400_BAD_REQUEST)

        return Response({'message': 'Quota created successfully', 'id': quota.id})

    @action(detail=False, methods=['patch'], url_path='update/(?P<quota_id>[0-9]+)')
    def update_quota(self, request, quota_id=None):
        """PATCH /api/quotas/update/{quota_id}/ - Update an existing quota"""
        try:
            quota = Quota.objects.get(id=quota_id)
        except Quota.DoesNotExist:
            return Response({'error': 'Quota not found'}, status=status.HTTP_404_NOT_FOUND)

        quota.target = request.data.get('target', quota.target)
        quota.target_a = request.data.get('target_a', quota.target_a)
        quota.target_b = request.data.get('target_b', quota.target_b)
        quota.target_c = request.data.get('target_c', quota.target_c)
        quota.actual = request.data.get('actual', quota.actual)
        quota.actual_a = request.data.get('actual_a', quota.actual_a)
        quota.actual_b = request.data.get('actual_b', quota.actual_b)
        quota.actual_c = request.data.get('actual_c', quota.actual_c)
        quota.status = request.data.get('status', quota.status)
        quota.save()

        return Response({'message': 'Quota updated successfully'})

    @action(detail=False, methods=['post'])
    def carry_forward(self, request):
        """POST /api/quotas/carry-forward/ - Carry forward unused quotas to the next day"""
        today = timezone.now().date()
        unfinished_quotas = Quota.objects.filter(day__lt=today, status='active', carry_forward_available=True)

        for quota in unfinished_quotas:
            unused = quota.unused_quotas
            if unused > 0:
                # Find next day quota
                next_day = quota.day + timezone.timedelta(days=1)
                next_quota = Quota.objects.filter(day=next_day).first()
                if next_quota:
                    next_quota.target += unused
                    next_quota.save()
                    # Notify admin (for now, just log; in real app, send email/notification)
                    print(f"Carried forward {unused} from {quota.day} to {next_day}")
                else:
                    # No next day quota, notify admin
                    print(f"No next day quota for {next_day}, unused: {unused} from {quota.day}")

        # Close finished days
        Quota.objects.filter(day__lt=today, status='active').update(status='closed')

        return Response({'message': 'Carry forward completed'})

    @action(detail=False, methods=['get'], url_path='active-pos/(?P<day>\d{4}-\d{2}-\d{2})')
    def get_active_pos(self, request, day=None):
        """GET /api/quotas/active-pos/{day}/ - Get active POS for a day"""
        try:
            from datetime import datetime
            day_date = datetime.strptime(day, '%Y-%m-%d').date()
            active_pos = DailyActivePOS.objects.filter(day=day_date).select_related('pos')
            data = [{'id': ap.pos.id, 'name': ap.pos.name} for ap in active_pos]
            return Response(data)
        except ValueError:
            return Response({'error': 'Invalid day'}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'], url_path='active-pos/(?P<day>\d{4}-\d{2}-\d{2})')
    def set_active_pos(self, request, day=None):
        """POST /api/quotas/active-pos/{day}/ - Set active POS for a day (expects list of pos_ids)"""
        try:
            from datetime import datetime
            day_date = datetime.strptime(day, '%Y-%m-%d').date()
            pos_ids = request.data.get('pos_ids', [])
            if not isinstance(pos_ids, list):
                return Response({'error': 'pos_ids must be a list'}, status=status.HTTP_400_BAD_REQUEST)
            # Clear existing
            DailyActivePOS.objects.filter(day=day_date).delete()
            # Add new
            for pos_id in pos_ids:
                DailyActivePOS.objects.create(day=day_date, pos_id=pos_id)
            return Response({'message': f'Active POS set for day {day}'})
        except (ValueError, Exception) as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['get'])
    def current_status(self, request):
        """GET /api/quotas/current-status/ - Get current quota status"""
        data = get_current_status()
        return Response(data)

    @action(detail=False, methods=['post'])
    def redistribute(self, request):
        """POST /api/quotas/redistribute/ - Redistribute unused quotas"""
        redistribute_quotas()
        return Response({'message': 'Redistribution completed'})

    @action(detail=False, methods=['get'])
    def campaign_projection(self, request):
        """GET /api/quotas/campaign-projection/ - Get campaign projection"""
        pos_id = request.query_params.get('pos')
        data = get_campaign_projection(pos_id=pos_id)
        return Response(data)

    @action(detail=False, methods=['patch'], url_path='day/(?P<day>\d{4}-\d{2}-\d{2})/adjust')
    def adjust(self, request, day=None):
        """PATCH /api/quotas/day/{day}/adjust/ - Adjust quota for a day"""
        try:
            from datetime import datetime
            day_date = datetime.strptime(day, '%Y-%m-%d').date()
            new_target = request.data.get('target')
            if new_target is None:
                return Response({'error': 'target is required'}, status=status.HTTP_400_BAD_REQUEST)
            adjust_day_quota(day_date, new_target)
            return Response({'message': f'Quota for day {day} adjusted'})
        except ValueError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Quota.DoesNotExist:
            return Response({'error': 'Quota not found'}, status=status.HTTP_404_NOT_FOUND)

    @action(detail=False, methods=['post'])
    def auto_redistribute(self, request):
        """POST /api/quotas/auto-redistribute/ - Auto redistribute quotas"""
        redistribute_quotas()
        return Response({'message': 'Auto redistribution completed'})

    @action(detail=False, methods=['get'], url_path='day/(?P<day>\d{4}-\d{2}-\d{2})/distribution')
    def distribution(self, request, day=None):
        """GET /api/quotas/day/{day}/distribution/ - Get distribution for a day"""
        try:
            from datetime import datetime
            day_date = datetime.strptime(day, '%Y-%m-%d').date()
            active_pos = get_active_pos_for_day(day_date)
            data = [{'id': ap.pos.id, 'name': ap.pos.name} for ap in active_pos]
            return Response(data)
        except ValueError:
            return Response({'error': 'Invalid day'}, status=status.HTTP_400_BAD_REQUEST)
