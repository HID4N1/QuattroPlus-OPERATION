from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from django.db import transaction
from .models import Game, Ticket, Winner, Gift
from .serializers import GameSerializer, TicketSerializer, WinnerSerializer, GiftSerializer
from cores.exceptions import GameRuleViolationError, InsufficientQuotaError, AgentLimitExceededError
from cores.constants import GAME_RULES, GIFT_RANGES, AGENT_LIMITS
from quotas.models import Quota
from users.permessions import IsAdminOrSupervisor

class GameViewSet(viewsets.ModelViewSet):
    queryset = Game.objects.all()
    serializer_class = GameSerializer
    permission_classes = [IsAuthenticated, IsAdminOrSupervisor]

    @action(detail=True, methods=['post'])
    def draw_numbers(self, request, pk=None):
        game = self.get_object()
        if game.status == 'completed':
            return Response({'error': 'Game already completed'}, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            game.draw_numbers()

            # Determine winners and create Winner objects
            tickets = game.tickets.all()
            for ticket in tickets:
                matches = len(set(ticket.numbers) & set(game.drawn_numbers))
                if matches >= GAME_RULES['min_matches']:
                    # Calculate prize based on matches and stake
                    multiplier = 1.0  # Default multiplier
                    if matches == 2:
                        multiplier = 3.0
                    elif matches == 3:
                        multiplier = 7.0
                    elif matches == 4:
                        multiplier = 15.0

                    prize_amount = ticket.stake * multiplier

                    # Create winner
                    Winner.objects.create(
                        ticket=ticket,
                        prize_amount=prize_amount,
                        matches_count=matches
                    )

                    # Update quota for the day
                    today = timezone.now().date()
                    try:
                        quota = Quota.objects.get(day=today.day)
                        quota.actual_winners += 1
                        quota.save()
                    except Quota.DoesNotExist:
                        # If no quota for today, skip (shouldn't happen in normal operation)
                        pass

        serializer = self.get_serializer(game)
        return Response(serializer.data)

class TicketViewSet(viewsets.ModelViewSet):
    queryset = Ticket.objects.all()
    serializer_class = TicketSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.role == 'AGENT':
            return Ticket.objects.filter(agent=user)
        return Ticket.objects.all()

    def perform_create(self, serializer):
        agent = self.request.user
        # Check agent limits
        today_tickets = Ticket.objects.filter(agent=agent, created_at__date=timezone.now().date()).count()
        if today_tickets >= AGENT_LIMITS['daily_ticket_capacity']:
            raise AgentLimitExceededError("Daily ticket limit exceeded")

        # Check quota for the day
        today = timezone.now().date()
        try:
            quota = Quota.objects.get(day=today.day)
            if quota.actual_winners >= quota.target_winners:
                raise InsufficientQuotaError("Daily quota exceeded")
        except Quota.DoesNotExist:
            # For testing, create quota if not exists (only if day is valid)
            if 1 <= today.day <= 12:
                quota = Quota.objects.get_or_create(day=today.day, defaults={'target_winners': 652})[0]
            else:
                # For testing, if day > 12, use day 1
                quota = Quota.objects.get_or_create(day=1, defaults={'target_winners': 652})[0]

        serializer.save(agent=agent)

class GiftViewSet(viewsets.ModelViewSet):
    queryset = Gift.objects.all()
    serializer_class = GiftSerializer
    permission_classes = [IsAuthenticated, IsAdminOrSupervisor]

class WinnerViewSet(viewsets.ModelViewSet):
    queryset = Winner.objects.all()
    serializer_class = WinnerSerializer
    permission_classes = [IsAuthenticated, IsAdminOrSupervisor]

    @action(detail=True, methods=['post'])
    def claim_gift(self, request, pk=None):
        winner = self.get_object()
        if winner.gift_claimed:
            return Response({'error': 'Gift already claimed'}, status=status.HTTP_400_BAD_REQUEST)
        if not winner.gift or winner.gift.stock_quantity <= 0:
            return Response({'error': 'No gift available'}, status=status.HTTP_400_BAD_REQUEST)
        winner.gift_claimed = True
        winner.claimed_at = timezone.now()
        winner.gift.stock_quantity -= 1
        winner.gift.save()
        winner.save()
        serializer = self.get_serializer(winner)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def unclaimed(self, request):
        unclaimed = Winner.objects.filter(gift_claimed=False)
        serializer = self.get_serializer(unclaimed, many=True)
        return Response(serializer.data)
