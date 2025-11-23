from django.shortcuts import render
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Count, Sum, Case, When, Value, CharField, F, IntegerField, Q
from django.db.models.functions import TruncDate
from django.http import HttpResponse
from django.utils import timezone
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment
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

class DailyReportDownloadView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        today = timezone.now().date()

        # Create workbook
        wb = Workbook()
        wb.remove(wb.active)  # Remove default sheet

        # Sheet 1: Winners per POS
        ws1 = wb.create_sheet("Winners per POS")
        ws1['A1'] = "Daily Report - Winners per POS"
        ws1['A1'].font = Font(bold=True, size=14)
        ws1['A2'] = f"Date: {today}"
        ws1['A3'] = "Point of Sale"
        ws1['B3'] = "Winners Count"
        ws1['A3'].font = Font(bold=True)
        ws1['B3'].font = Font(bold=True)

        queryset = Winner.objects.select_related('ticket__agent__point_of_sale')
        if user.role == CustomUser.Roles.SUPERVISOR:
            queryset = queryset.filter(ticket__agent__supervisor=user)

        winners_per_pos = (
            queryset.filter(ticket__game__game_date=today)
            .values('ticket__agent__point_of_sale__name')
            .annotate(winners_count=Count('id'))
            .order_by('-winners_count')
        )

        for row_num, item in enumerate(winners_per_pos, start=4):
            ws1.cell(row=row_num, column=1, value=item['ticket__agent__point_of_sale__name'])
            ws1.cell(row=row_num, column=2, value=item['winners_count'])

        # Sheet 2: Winners per Range
        ws2 = wb.create_sheet("Winners per Range")
        ws2['A1'] = "Daily Report - Winners per Range"
        ws2['A1'].font = Font(bold=True, size=14)
        ws2['A2'] = f"Date: {today}"
        ws2['A3'] = "Range"
        ws2['B3'] = "Winners Count"
        ws2['A3'].font = Font(bold=True)
        ws2['B3'].font = Font(bold=True)

        queryset = Winner.objects.select_related('ticket')
        if user.role == CustomUser.Roles.SUPERVISOR:
            queryset = queryset.filter(ticket__agent__supervisor=user)

        winners_per_range = (
            queryset.filter(ticket__game__game_date=today)
            .annotate(
                range=Case(
                    When(ticket__stake__gte=GIFT_RANGES['A']['min'], then=Value('A (50+)')),
                    When(ticket__stake__gte=GIFT_RANGES['B']['min'], ticket__stake__lt=GIFT_RANGES['A']['min'], then=Value('B (10-50)')),
                    default=Value('C (5-10)'),
                    output_field=CharField()
                )
            )
            .values('range')
            .annotate(winners_count=Count('id'))
            .order_by('range')
        )

        for row_num, item in enumerate(winners_per_range, start=4):
            ws2.cell(row=row_num, column=1, value=item['range'])
            ws2.cell(row=row_num, column=2, value=item['winners_count'])

        # Sheet 3: POS Statistics
        ws3 = wb.create_sheet("POS Statistics")
        ws3['A1'] = "Daily Report - POS Statistics"
        ws3['A1'].font = Font(bold=True, size=14)
        ws3['A2'] = f"Date: {today}"
        ws3['A3'] = "POS Name"
        ws3['B3'] = "Total Tickets"
        ws3['C3'] = "Total Winners"
        ws3['D3'] = "Total Stake"
        ws3['A3'].font = Font(bold=True)
        ws3['B3'].font = Font(bold=True)
        ws3['C3'].font = Font(bold=True)
        ws3['D3'].font = Font(bold=True)

        queryset = PointOfSale.objects
        if user.role == CustomUser.Roles.SUPERVISOR:
            queryset = queryset.filter(agents__supervisor=user).distinct()

        pos_stats = (
            queryset
            .annotate(
                total_tickets=Count('agents__tickets', filter=Q(agents__tickets__game__game_date=today)),
                total_winners=Count('agents__tickets__winner', filter=Q(agents__tickets__game__game_date=today)),
                total_stake=Sum('agents__tickets__stake', filter=Q(agents__tickets__game__game_date=today))
            )
            .values('name', 'total_tickets', 'total_winners', 'total_stake')
        )

        for row_num, item in enumerate(pos_stats, start=4):
            ws3.cell(row=row_num, column=1, value=item['name'])
            ws3.cell(row=row_num, column=2, value=item['total_tickets'])
            ws3.cell(row=row_num, column=3, value=item['total_winners'])
            ws3.cell(row=row_num, column=4, value=item['total_stake'])

        # Sheet 4: Tickets Summary
        ws4 = wb.create_sheet("Tickets Summary")
        ws4['A1'] = "Daily Report - Tickets Summary"
        ws4['A1'].font = Font(bold=True, size=14)
        ws4['A2'] = f"Date: {today}"
        ws4['A3'] = "TRNS"
        ws4['B3'] = "Phone Number"
        ws4['C3'] = "Stake"
        ws4['D3'] = "POS"
        ws4['E3'] = "Is Quattro Plus"
        # after OCR integration
        # dettaillat
        # CRC
        # age verified
        ws4['A3'].font = Font(bold=True)
        ws4['B3'].font = Font(bold=True)
        ws4['C3'].font = Font(bold=True)
        ws4['D3'].font = Font(bold=True)
        ws4['E3'].font = Font(bold=True)

        queryset = Ticket.objects.filter(game__game_date=today).select_related('agent__point_of_sale')
        if user.role == CustomUser.Roles.SUPERVISOR:
            queryset = queryset.filter(agent__supervisor=user)

        tickets_summary = (
            queryset
            .values('external_ticket_number', 'phone_number', 'stake', 'agent__point_of_sale__name', 'Is_quatro_plus')
            .order_by('external_ticket_number')
        )

        for row_num, item in enumerate(tickets_summary, start=4):
            ws4.cell(row=row_num, column=1, value=item['external_ticket_number'])
            ws4.cell(row=row_num, column=2, value=item['phone_number'])
            ws4.cell(row=row_num, column=3, value=item['stake'])
            ws4.cell(row=row_num, column=4, value=item['agent__point_of_sale__name'])
            ws4.cell(row=row_num, column=5, value=item['Is_quatro_plus'])

        # Sheet 5: Gift Stock Levels
        ws5 = wb.create_sheet("Gift Stock Levels")
        ws5['A1'] = "Daily Report - Gift Stock Levels"
        ws5['A1'].font = Font(bold=True, size=14)
        ws5['A2'] = f"Date: {today}"
        ws5['A3'] = "Gift Name"
        ws5['B3'] = "Range"
        ws5['C3'] = "Stock Quantity"
        ws5['A3'].font = Font(bold=True)
        ws5['B3'].font = Font(bold=True)
        ws5['C3'].font = Font(bold=True)

        stock_levels = (
            Gift.objects.all()
            .values('name', 'range', 'stock_quantity')
            .order_by('range', 'name')
        )

        for row_num, item in enumerate(stock_levels, start=4):
            ws5.cell(row=row_num, column=1, value=item['name'])
            ws5.cell(row=row_num, column=2, value=item['range'])
            ws5.cell(row=row_num, column=3, value=item['stock_quantity'])

        # Prepare response
        response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response['Content-Disposition'] = f'attachment; filename=daily_report_{today}.xlsx'
        wb.save(response)
        return response
