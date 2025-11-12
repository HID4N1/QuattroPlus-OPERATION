from django.shortcuts import render
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Count, Sum, Case, When, Value, CharField, F, IntegerField
from django.db.models.functions import TruncDate
from games.models import Winner, Ticket, Game, Gift
from users.models import PointOfSale, CustomUser
from cores.constants import GIFT_RANGES
from .models import GiftClaim, GiftStockHistory

class WinnersPerPOSView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        queryset = Winner.objects.select_related('ticket__agent__point_of_sale')

        # Filter based on role
        if user.role == CustomUser.Roles.SUPERVISOR:
            queryset = queryset.filter(ticket__agent__supervisor=user)
        # Admin has global access, no filter

        winners_per_pos = (
            queryset
            .values('ticket__agent__point_of_sale__name')
            .annotate(winners_count=Count('id'))
            .order_by('-winners_count')
        )
        return Response(list(winners_per_pos))

class WinnersPerRangeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        queryset = Winner.objects.select_related('ticket')

        # Filter based on role
        if user.role == CustomUser.Roles.SUPERVISOR:
            queryset = queryset.filter(ticket__agent__supervisor=user)

        winners_per_range = (
            queryset
            .annotate(
                range=Case(
                    When(ticket__stake__gte=GIFT_RANGES['A']['min'], then=Value('A')),
                    When(ticket__stake__gte=GIFT_RANGES['B']['min'], ticket__stake__lt=GIFT_RANGES['A']['min'], then=Value('B')),
                    default=Value('C'),
                    output_field=CharField()
                )
            )
            .values('range')
            .annotate(winners_count=Count('id'))
            .order_by('range')
        )
        return Response(list(winners_per_range))

class WinnersPerDayView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from cores.constants import CAMPAIGN_DAYS
        from datetime import timedelta
        
        user = request.user
        queryset = Winner.objects.select_related('ticket__game')

        # Filter based on role
        if user.role == CustomUser.Roles.SUPERVISOR:
            queryset = queryset.filter(ticket__agent__supervisor=user)

        winners_per_day = (
            queryset
            .values('ticket__game__game_date')
            .annotate(winners_count=Count('id'))
            .order_by('ticket__game__game_date')
        )
        
        # Get the first game date to calculate campaign days
        first_game = Game.objects.order_by('game_date').first()
        campaign_start_date = first_game.game_date if first_game else None
        
        # Create a dictionary to map dates to winners
        winners_by_date = {
            item['ticket__game__game_date']: item['winners_count']
            for item in winners_per_day
        }
        
        # Format the response with campaign days (1-12)
        formatted_data = []
        if campaign_start_date:
            for day_num in range(1, CAMPAIGN_DAYS + 1):
                current_date = campaign_start_date + timedelta(days=day_num - 1)
                formatted_data.append({
                    'campaign_day': day_num,
                    'day': current_date,
                    'winners_count': winners_by_date.get(current_date, 0)
                })
        else:
            # Fallback if no games exist yet
            for day_num in range(1, CAMPAIGN_DAYS + 1):
                formatted_data.append({
                    'campaign_day': day_num,
                    'day': None,
                    'winners_count': 0
                })
        
        return Response(formatted_data)

class POSStatisticsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        queryset = PointOfSale.objects

        # Filter based on role
        if user.role == CustomUser.Roles.SUPERVISOR:
            queryset = queryset.filter(agents__supervisor=user).distinct()

        pos_stats = (
            queryset
            .annotate(
                total_tickets=Count('agents__tickets'),
                total_winners=Count('agents__tickets__winner'),
                total_stake=Sum('agents__tickets__stake')
            )
            .values('name', 'total_tickets', 'total_winners', 'total_stake')
        )
        return Response(list(pos_stats))

class TotalPlaysView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        queryset = PointOfSale.objects

        # Filter based on role
        if user.role == CustomUser.Roles.SUPERVISOR:
            queryset = queryset.filter(agents__supervisor=user).distinct()

        total_plays = (
            queryset
            .annotate(total_plays=Count('agents__tickets'))
            .values('name', 'total_plays')
        )
        return Response(list(total_plays))

class GiftClaimsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        queryset = GiftClaim.objects.select_related('winner__ticket__agent__point_of_sale')

        # Filter based on role
        if user.role == CustomUser.Roles.SUPERVISOR:
            queryset = queryset.filter(winner__ticket__agent__supervisor=user)

        claims_per_range = (
            queryset
            .values('gift_range')
            .annotate(claims_count=Count('id'))
            .order_by('gift_range')
        )
        return Response(list(claims_per_range))

class GiftStockLevelsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        # Admins and supervisors can view all gifts
        queryset = Gift.objects.all()

        stock_levels = (
            queryset
            .values('name', 'range', 'stock_quantity')
            .order_by('range', 'name')
        )
        return Response(list(stock_levels))

class GiftStockHistoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        queryset = GiftStockHistory.objects.select_related('gift')

        # Filter based on role if needed, but for now all can see
        history = (
            queryset
            .values('gift__name', 'change_amount', 'reason', 'timestamp')
            .order_by('-timestamp')
        )
        return Response(list(history))

class GiftStatisticsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        # Admins and supervisors can view all gifts
        queryset = Gift.objects.all()

        gift_stats = (
            queryset
            .annotate(
                claimed_count=Count('winner'),
                remaining=F('stock_quantity')
            )
            .values('name', 'range', 'stock_quantity', 'claimed_count', 'remaining')
            .order_by('range', 'name')
        )
        return Response(list(gift_stats))
