

from django.shortcuts import render
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import ValidationError

from django.db.models import Count, Sum, Case, When, Value, CharField, F, IntegerField, Q, DateField
from django.db.models.functions import TruncDate
from django.http import HttpResponse
from django.utils import timezone
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment
import logging
from datetime import datetime

from games.models import Winner, Ticket, Game, Gift
from users.models import PointOfSale, CustomUser, DailyPOSAssignment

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

        # Format the response with actual dates
        formatted_data = []
        for item in winners_per_day:
            formatted_data.append({
                'day': item['ticket__game__game_date'],
                'winners_count': item['winners_count']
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

    def get(self, request, date=None):
        user = request.user
        logger = logging.getLogger('django')
        
        # Handle date parameter
        if date:
            try:
                # Parse the date string (expecting YYYY-MM-DD format)
                target_date = datetime.strptime(date, '%Y-%m-%d').date()
            except ValueError:
                logger.error(f"DailyReportDownloadView: Invalid date format: {date}")
                return HttpResponse("Invalid date format. Expected YYYY-MM-DD.", status=400)
        else:
            # Default to today's date if no date provided
            target_date = timezone.now().date()
        
        logger.info(f"DailyReportDownloadView: Starting report generation for user {user.username} on {target_date}")


        try:
            logger.info(f"DailyReportDownloadView: Starting report generation for user {user.username} on {target_date}")
            
            # Create workbook
            wb = Workbook()
            wb.remove(wb.active) 

            # Filter based on user role
            base_ticket_query = Ticket.objects.filter(game__game_date=target_date).select_related('agent__point_of_sale', 'game')
            if user.role == CustomUser.Roles.SUPERVISOR:
                base_ticket_query = base_ticket_query.filter(agent__supervisor=user)

            base_winner_query = Winner.objects.select_related('ticket__agent__point_of_sale', 'gift')
            if user.role == CustomUser.Roles.SUPERVISOR:
                base_winner_query = base_winner_query.filter(ticket__agent__supervisor=user)

            # Check if we have any data for target_date
            tickets_count = base_ticket_query.count()
            winners_count = base_winner_query.filter(ticket__game__game_date=target_date).count()
            
            logger.info(f"DailyReportDownloadView: Found {tickets_count} tickets and {winners_count} winners for {target_date}")
            
            # If no data exists for target_date, create empty report with informative message
            if tickets_count == 0:
                logger.warning(f"DailyReportDownloadView: No tickets found for {target_date}")
                # Create empty workbook with informative message
                ws = wb.create_sheet("EMPTY_REPORT")
                ws['A1'] = f"Daily Report - {target_date}"
                ws['A1'].font = Font(bold=True, size=14)
                ws['A2'] = "No data available for this date"
                ws['A3'] = f"Tickets: {tickets_count}, Winners: {winners_count}"
                
                response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
                response['Content-Disposition'] = f'attachment; filename=daily_report_{target_date}.xlsx'
                wb.save(response)
                return response


            # Sheet 1: EXTRACTION
            ws1 = wb.create_sheet("EXTRACTION")
            ws1['A1'] = "Daily Report - EXTRACTION"
            ws1['A1'].font = Font(bold=True, size=14)
            ws1['A2'] = f"Date: {target_date}"
            
            # Headers
            headers = ["ANIMATEUR", "DATE", "TIME LOGIN", "", "CODE DETTAILLANT", "JEU", "TRNS", "MONTANT DE LA MISE", "GIFT"]
            for col, header in enumerate(headers, 1):
                ws1.cell(row=3, column=col, value=header)
                ws1.cell(row=3, column=col).font = Font(bold=True)


            # Get extraction data
            extraction_data = []
            tickets = base_ticket_query.order_by('created_at')
            logger.info(f"DailyReportDownloadView: Processing {tickets.count()} tickets for extraction sheet")
            
            for ticket in tickets:
                try:
                    # Validate ticket has required relationships
                    if not ticket.agent or not ticket.game:
                        logger.warning(f"DailyReportDownloadView: Skipping ticket {ticket.id} - missing agent or game")
                        continue
                    
                    # Get login time (using ticket creation time as proxy for login time)
                    login_time = ticket.created_at.strftime('%H:%M:%S') if ticket.created_at else ""
                    
                    # Get gift info if ticket has a winner
                    gift_name = ""
                    try:
                        winner = Winner.objects.get(ticket=ticket)
                        if winner.gift:
                            gift_name = winner.gift.name
                    except Winner.DoesNotExist:
                        pass
                    
                    # Get POS name - safe approach with better error handling
                    pos_name = ""
                    try:
                        # First try daily assignment
                        if hasattr(ticket.agent, 'get_current_pos'):

                            current_pos = ticket.agent.get_current_pos(target_date)
                            if current_pos:
                                pos_name = current_pos.name
                        # Fallback to legacy point_of_sale
                        elif ticket.agent.point_of_sale:
                            pos_name = ticket.agent.point_of_sale.name
                    except Exception as e:
                        logger.warning(f"DailyReportDownloadView: Error getting POS for agent {ticket.agent.username}: {e}")
                        pass
                    

                    # Game type: "quattro" or "quattroplus"
                    game_type = "quattroplus" if ticket.Is_quatro_plus else "quattro"
                    
                    extraction_data.append([
                        ticket.agent.username or "",           # ANIMATEUR
                        ticket.game.game_date.strftime('%Y-%m-%d'),  # DATE
                        login_time,                      # TIME LOGIN
                        "",                              # Empty column (col 4)
                        pos_name,                        # CODE DETTAILLANT
                        game_type,                       # JEU
                        ticket.external_ticket_number or "",   # TRNS
                        float(ticket.stake) if ticket.stake else 0,  # MONTANT DE LA MISE
                        gift_name                        # GIFT
                    ])
                except Exception as e:
                    logger.error(f"DailyReportDownloadView: Error processing ticket {ticket.id}: {e}")
                    # Skip problematic tickets
                    continue
            
            logger.info(f"DailyReportDownloadView: Successfully processed {len(extraction_data)} tickets for extraction sheet")

            # Populate extraction sheet
            for row_num, row_data in enumerate(extraction_data, 4):
                for col_num, value in enumerate(row_data, 1):
                    ws1.cell(row=row_num, column=col_num, value=value)


            # Sheet 2: RECAP
            ws2 = wb.create_sheet("RECAP")
            ws2['A1'] = "Daily Report - RECAP"
            ws2['A1'].font = Font(bold=True, size=14)
            ws2['A2'] = f"Date: {target_date}"
            
            # Headers
            recap_headers = ["ANIMATEUR", "DATE", "CODE DETTAILLANT", "TOTAL MONTANT DE MISE", "GIFT NAME", "NUMBER OF GIFT DISTRIBUTED"]
            for col, header in enumerate(recap_headers, 1):
                ws2.cell(row=3, column=col, value=header)
                ws2.cell(row=3, column=col).font = Font(bold=True)


            # Get recap data - aggregate by agent
            recap_query = (
                base_ticket_query
                .values('agent__username', 'agent__id')
                .annotate(
                    total_stake=Sum('stake'),

                    date=Value(target_date, output_field=DateField())
                )
                .order_by('agent__username')
            )


            recap_data = []
            logger.info(f"DailyReportDownloadView: Processing {recap_query.count()} agents for recap sheet")
            
            for item in recap_query:
                try:
                    # Validate agent exists
                    if not item['agent__id']:
                        logger.warning(f"DailyReportDownloadView: Skipping recap entry - missing agent ID")
                        continue
                        
                    agent = CustomUser.objects.get(id=item['agent__id'])
                    if not agent:
                        logger.warning(f"DailyReportDownloadView: Agent {item['agent__id']} not found")
                        continue
                    
                    pos_name = ""
                    try:
                        # First try daily assignment
                        if hasattr(agent, 'get_current_pos'):

                            current_pos = agent.get_current_pos(target_date)
                            if current_pos:
                                pos_name = current_pos.name
                        # Fallback to legacy point_of_sale
                        elif agent.point_of_sale:
                            pos_name = agent.point_of_sale.name
                    except Exception as e:
                        logger.warning(f"DailyReportDownloadView: Error getting POS for agent {agent.username}: {e}")
                        pass
                    

                    # Get most common gift name for this agent on target_date
                    agent_winners = base_winner_query.filter(ticket__agent=agent)
                    gift_name = ""
                    gift_count = 0
                    
                    if agent_winners.exists():
                        # Get most awarded gift for this agent
                        gift_counts = {}
                        for winner in agent_winners:
                            if winner.gift and winner.gift.name:
                                gift_name = winner.gift.name
                                gift_counts[gift_name] = gift_counts.get(gift_name, 0) + 1
                        
                        if gift_counts:
                            gift_name = max(gift_counts.items(), key=lambda x: x[1])[0]
                            gift_count = gift_counts[gift_name]
                    
                    recap_data.append([
                        item['agent__username'] or "",     # ANIMATEUR
                        item['date'].strftime('%Y-%m-%d'),  # DATE
                        pos_name,                    # CODE DETTAILLANT
                        float(item['total_stake']) if item['total_stake'] else 0,  # TOTAL MONTANT DE MISE
                        gift_name,                   # GIFT NAME
                        gift_count                   # NUMBER OF GIFT DISTRIBUTED
                    ])
                except Exception as e:
                    logger.error(f"DailyReportDownloadView: Error processing recap for agent {item.get('agent__id', 'unknown')}: {e}")
                    # Skip problematic agents
                    continue
            
            logger.info(f"DailyReportDownloadView: Successfully processed {len(recap_data)} agents for recap sheet")

            # Populate recap sheet
            for row_num, row_data in enumerate(recap_data, 4):
                for col_num, value in enumerate(row_data, 1):
                    ws2.cell(row=row_num, column=col_num, value=value)



            # Sheet 3: Winners per POS
            ws3 = wb.create_sheet("Winners per POS")
            ws3['A1'] = "Daily Report - Winners per POS"
            ws3['A1'].font = Font(bold=True, size=14)
            ws3['A2'] = f"Date: {target_date}"
            ws3['A3'] = "Point of Sale"
            ws3['B3'] = "Winners Count"
            ws3['A3'].font = Font(bold=True)
            ws3['B3'].font = Font(bold=True)


            try:
                winners_per_pos = (
                    base_winner_query.filter(ticket__game__game_date=target_date)
                    .values('ticket__agent__point_of_sale__name')
                    .annotate(winners_count=Count('id'))
                    .order_by('-winners_count')
                )
                
                logger.info(f"DailyReportDownloadView: Found {winners_per_pos.count()} POS with winners")
                
                for row_num, item in enumerate(winners_per_pos, 4):
                    ws3.cell(row=row_num, column=1, value=item['ticket__agent__point_of_sale__name'] or "Unknown POS")
                    ws3.cell(row=row_num, column=2, value=item['winners_count'])
                    
                logger.info(f"DailyReportDownloadView: Successfully populated winners per POS sheet")
                
            except Exception as e:
                logger.error(f"DailyReportDownloadView: Error populating winners per POS sheet: {e}")
                ws3.cell(row=4, column=1, value="Error loading winners per POS data")
                ws3.cell(row=4, column=2, value=str(e))



            # Sheet 4: Winners per Range
            ws4 = wb.create_sheet("Winners per Range")
            ws4['A1'] = "Daily Report - Winners per Range"
            ws4['A1'].font = Font(bold=True, size=14)
            ws4['A2'] = f"Date: {target_date}"
            ws4['A3'] = "Range"
            ws4['B3'] = "Winners Count"
            ws4['A3'].font = Font(bold=True)
            ws4['B3'].font = Font(bold=True)


            try:
                winners_per_range = (
                    base_winner_query.filter(ticket__game__game_date=target_date)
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
                
                logger.info(f"DailyReportDownloadView: Found {winners_per_range.count()} ranges with winners")
                
                for row_num, item in enumerate(winners_per_range, 4):
                    ws4.cell(row=row_num, column=1, value=item['range'])
                    ws4.cell(row=row_num, column=2, value=item['winners_count'])
                    
                logger.info(f"DailyReportDownloadView: Successfully populated winners per range sheet")
                
            except Exception as e:
                logger.error(f"DailyReportDownloadView: Error populating winners per range sheet: {e}")
                ws4.cell(row=4, column=1, value="Error loading winners per range data")
                ws4.cell(row=4, column=2, value=str(e))



            # Sheet 5: Tickets Summary
            ws5 = wb.create_sheet("Tickets Summary")
            ws5['A1'] = "Daily Report - Tickets Summary"
            ws5['A1'].font = Font(bold=True, size=14)
            ws5['A2'] = f"Date: {target_date}"
            ws5['A3'] = "TRNS"
            ws5['B3'] = "Phone Number"
            ws5['C3'] = "Stake"
            ws5['D3'] = "POS"
            ws5['E3'] = "Is Quattro Plus"
            ws5['A3'].font = Font(bold=True)
            ws5['B3'].font = Font(bold=True)
            ws5['C3'].font = Font(bold=True)
            ws5['D3'].font = Font(bold=True)
            ws5['E3'].font = Font(bold=True)

            try:
                tickets_summary = (
                    base_ticket_query
                    .values('external_ticket_number', 'phone_number', 'stake', 'agent__point_of_sale__name', 'Is_quatro_plus')
                    .order_by('external_ticket_number')
                )
                
                logger.info(f"DailyReportDownloadView: Found {tickets_summary.count()} tickets for summary sheet")
                
                for row_num, item in enumerate(tickets_summary, 4):
                    ws5.cell(row=row_num, column=1, value=item['external_ticket_number'] or "")
                    ws5.cell(row=row_num, column=2, value=item['phone_number'] or "")
                    ws5.cell(row=row_num, column=3, value=float(item['stake']) if item['stake'] else 0)
                    ws5.cell(row=row_num, column=4, value=item['agent__point_of_sale__name'] or "Unknown POS")
                    ws5.cell(row=row_num, column=5, value=item['Is_quatro_plus'])
                    
                logger.info(f"DailyReportDownloadView: Successfully populated tickets summary sheet")
                
            except Exception as e:
                logger.error(f"DailyReportDownloadView: Error populating tickets summary sheet: {e}")
                ws5.cell(row=4, column=1, value="Error loading tickets summary data")
                ws5.cell(row=4, column=2, value=str(e))


            # Prepare response
            response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
            response['Content-Disposition'] = f'attachment; filename=daily_report_{target_date}.xlsx'
            wb.save(response)
            return response
            


        except Exception as e:
            # Enhanced error logging with detailed context
            logger.error(f"DailyReportDownloadView error: {str(e)}", exc_info=True)
            logger.error(f"Error details: Type={type(e).__name__}, Message={str(e)}")
            
            # Log user context
            try:
                logger.error(f"User: {user.username}, Role: {user.role}")
            except:
                logger.error("Could not log user context")
            

            # Log query context - only if variables exist
            try:
                logger.error(f"Query date: {target_date}")
            except:
                logger.error("Could not log query date")
            

            # Return a more detailed error response for debugging
            error_message = f"Error generating daily report: {type(e).__name__}: {str(e)}"
            error_response = HttpResponse(error_message, status=500)
            return error_response
