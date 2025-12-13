
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from .models import Quota, PosLimit
from users.permessions import IsAdminOrSupervisor
from django.utils import timezone

from .utils import get_current_status, redistribute_quotas, get_campaign_projection
from .services.pos_limits import get_pos_winner_limits, get_pos_current_winners
from .services.quota_pos_limits import (
    create_or_update_pos_limits_for_quota,
    redistribute_pos_limits_for_day,
    cleanup_orphaned_pos_limits,
    sync_pos_limits_for_all_quotas
)


@method_decorator(csrf_exempt, name='dispatch')
class QuotaViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated, IsAdminOrSupervisor]

    @action(detail=False, methods=['get'], url_path='list-quotas')
    def list_quotas(self, request):
        """GET /api/quotas/list-quotas/ - List all quotas"""
        quotas = Quota.objects.all().order_by('day')
        data = []
        for quota in quotas:
            quota.update_actual_winners()  # Sync actual winners with DB

            data.append({
                'id': quota.id,
                'day': quota.day.strftime('%Y-%m-%d'),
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
    @method_decorator(csrf_exempt)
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
    @method_decorator(csrf_exempt)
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
    @method_decorator(csrf_exempt)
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

    @action(detail=False, methods=['get'])
    def current_status(self, request):
        """GET /api/quotas/current-status/ - Get current quota status"""
        data = get_current_status()
        return Response(data)


    @action(detail=False, methods=['post'])
    @method_decorator(csrf_exempt)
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


    @action(detail=False, methods=['post'])
    @method_decorator(csrf_exempt)
    def auto_redistribute(self, request):
        """POST /api/quotas/auto-redistribute/ - Auto redistribute quotas"""
        redistribute_quotas()
        return Response({'message': 'Auto redistribution completed'})




    @action(detail=False, methods=['get'], url_path='pos-limits')
    def pos_limits_list(self, request):
        """GET /api/quotas/pos-limits/ - List POS limits for a specific day"""
        day = request.query_params.get('day')
        if not day:
            return Response({'error': 'day parameter is required'}, status=status.HTTP_400_BAD_REQUEST)

        pos_limits = PosLimit.objects.filter(day=day, is_active=True)
        data = []
        for limit in pos_limits:

            data.append({
                'id': limit.id,
                'day': limit.day.strftime('%Y-%m-%d'),
                'pos': limit.pos.id,
                'pos_name': limit.pos.name,
                'max_winners_a': limit.max_winners_a,
                'max_winners_b': limit.max_winners_b,
                'max_winners_c': limit.max_winners_c,
                'is_active': limit.is_active
            })
        return Response(data)



    @action(detail=False, methods=['post'], url_path='pos-limits-create')
    @method_decorator(csrf_exempt)
    def create_pos_limit(self, request):
        """POST /api/quotas/pos-limits/ - Create a new POS limit"""
        day = request.data.get('day')
        pos_id = request.data.get('pos')
        max_winners_a = request.data.get('max_winners_a', 0)
        max_winners_b = request.data.get('max_winners_b', 0)
        max_winners_c = request.data.get('max_winners_c', 0)
        is_active = request.data.get('is_active', True)

        if not day or not pos_id:
            return Response({'error': 'day and pos are required'}, status=status.HTTP_400_BAD_REQUEST)

        pos_limit, created = PosLimit.objects.get_or_create(
            day=day,
            pos_id=pos_id,
            defaults={
                'max_winners_a': max_winners_a,
                'max_winners_b': max_winners_b,
                'max_winners_c': max_winners_c,
                'is_active': is_active
            }
        )
        if not created:
            return Response({'error': 'POS limit already exists for this day and POS'}, status=status.HTTP_400_BAD_REQUEST)

        return Response({
            'message': 'POS limit created successfully',
            'id': pos_limit.id
        })

    @action(detail=True, methods=['put'], url_path='pos-limits')
    def update_pos_limit(self, request, pk=None):
        """PUT /api/quotas/pos-limits/{id}/ - Update a POS limit"""
        try:
            pos_limit = PosLimit.objects.get(id=pk)
        except PosLimit.DoesNotExist:
            return Response({'error': 'POS limit not found'}, status=status.HTTP_404_NOT_FOUND)

        pos_limit.max_winners_a = request.data.get('max_winners_a', pos_limit.max_winners_a)
        pos_limit.max_winners_b = request.data.get('max_winners_b', pos_limit.max_winners_b)
        pos_limit.max_winners_c = request.data.get('max_winners_c', pos_limit.max_winners_c)
        pos_limit.is_active = request.data.get('is_active', pos_limit.is_active)
        pos_limit.save()

        return Response({'message': 'POS limit updated successfully'})

    @action(detail=True, methods=['delete'], url_path='pos-limits')
    def delete_pos_limit(self, request, pk=None):
        """DELETE /api/quotas/pos-limits/{id}/ - Delete a POS limit"""
        try:
            pos_limit = PosLimit.objects.get(id=pk)
        except PosLimit.DoesNotExist:
            return Response({'error': 'POS limit not found'}, status=status.HTTP_404_NOT_FOUND)

        pos_limit.delete()
        return Response({'message': 'POS limit deleted successfully'})

    @action(detail=False, methods=['get'], url_path='pos-current-winners')
    def get_pos_current_winners(self, request):
        """GET /api/quotas/pos-current-winners/ - Get current winners for POS on a specific day"""
        day = request.query_params.get('day')
        pos_id = request.query_params.get('pos')
        if not day or not pos_id:
            return Response({'error': 'day and pos parameters are required'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            from datetime import datetime
            day_date = datetime.fromisoformat(day).date()
            current_winners = get_pos_current_winners(day_date, int(pos_id))
            return Response(current_winners)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


    @action(detail=False, methods=['get'], url_path='pos-calculated-limits')
    def get_pos_calculated_limits(self, request):
        """GET /api/quotas/pos-calculated-limits/ - Get calculated limits for all POS on a specific day"""
        day = request.query_params.get('day')
        if not day:
            return Response({
                'error': 'day parameter is required',
                'error_code': 'MISSING_DAY_PARAMETER',
                'data': {}
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            from datetime import datetime
            day_date = datetime.fromisoformat(day).date()
            quota = Quota.objects.filter(day=day_date).first()
            if not quota:
                return Response({
                    'error': f'No quota found for day {day_date}',
                    'error_code': 'NO_QUOTA_FOUND',
                    'data': {}
                }, status=status.HTTP_404_NOT_FOUND)

            calculated_limits = get_pos_winner_limits(day_date, quota)
            return Response({
                'data': calculated_limits,
                'quota_found': True
            })
        except Exception as e:
            return Response({
                'error': f'Error calculating POS limits: {str(e)}',
                'error_code': 'CALCULATION_ERROR',
                'data': {}
            }, status=status.HTTP_400_BAD_REQUEST)


    @action(detail=False, methods=['post'], url_path='sync-pos-limits')
    @method_decorator(csrf_exempt)
    def sync_pos_limits(self, request):
        """POST /api/quotas/sync-pos-limits/ - Sync POS limits for all quotas"""
        count = sync_pos_limits_for_all_quotas()
        return Response({
            'message': f'Successfully synced POS limits for {count} quotas',
            'quotas_synced': count
        })


    @action(detail=False, methods=['post'], url_path='redistribute-day-limits')
    @method_decorator(csrf_exempt)
    def redistribute_day_limits(self, request):
        """POST /api/quotas/redistribute-day-limits/ - Redistribute POS limits for a specific day"""
        day = request.data.get('day')
        if not day:
            return Response({'error': 'day parameter is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            from datetime import datetime
            day_date = datetime.fromisoformat(day).date()
            redistribute_pos_limits_for_day(day_date)
            return Response({'message': f'Successfully redistributed POS limits for {day}'})
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)



    @action(detail=False, methods=['post'], url_path='cleanup-orphaned-limits')
    @method_decorator(csrf_exempt)
    def cleanup_orphaned_limits(self, request):
        """POST /api/quotas/cleanup-orphaned-limits/ - Clean up orphaned POS limit records"""
        count = cleanup_orphaned_pos_limits()
        return Response({
            'message': f'Successfully cleaned up {count} orphaned POS limit records',
            'records_cleaned': count
        })


    @action(detail=False, methods=['get'], url_path='gift-distribution-stats')
    def get_gift_distribution_stats(self, request):
        """GET /api/quotas/gift-distribution-stats/ - Get gift distribution statistics across POS"""
        from games.models import Gift, Winner
        from django.db.models import Count
        from django.utils import timezone
        
        today = timezone.now().date()
        
        # Get POS-wise gift distribution
        distribution = {}
        gift_distribution = {}
        stock_alerts = []
        
        # Get all active POS
        from users.models import PointOfSale
        active_pos = PointOfSale.objects.filter(active=True)
        
        for pos in active_pos:
            pos_id = str(pos.id)
            distribution[pos_id] = {'A': 0, 'B': 0, 'C': 0}
            
            # Count winners per range for this POS today
            winners = Winner.objects.filter(
                ticket__pos=pos,
                ticket__game__game_date=today
            ).values('gift__range').annotate(count=Count('id'))
            
            for winner_data in winners:
                range_key = winner_data['gift__range']
                if range_key in distribution[pos_id]:
                    distribution[pos_id][range_key] = winner_data['count']
        
        # Get gift distribution per gift type
        gifts = Gift.objects.filter(is_deleted=False)
        for gift in gifts:
            gift_distribution[gift.name] = {}
            
            for pos in active_pos:
                count = Winner.objects.filter(
                    gift=gift,
                    ticket__pos=pos,
                    ticket__game__game_date=today
                ).count()
                gift_distribution[gift.name][str(pos.id)] = count
        
        # Generate stock alerts
        for gift in gifts:
            days_remaining = gift.stock_quantity / 25  # Assuming 25 winners per day average
            if days_remaining < 7:
                severity = 'critical' if days_remaining < 3 else 'warning'
                stock_alerts.append({
                    'gift': gift.name,
                    'severity': severity,
                    'message': f'Low stock: {gift.stock_quantity} units remaining (~{days_remaining:.1f} days)',
                    'stock': gift.stock_quantity,
                    'range': gift.range
                })
        
        return Response({
            'distribution': distribution,
            'giftDistribution': gift_distribution,
            'stockAlerts': stock_alerts
        })



