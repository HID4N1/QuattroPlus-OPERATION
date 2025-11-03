import logging
from rest_framework import viewsets, status, serializers
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from django.db import transaction, IntegrityError
from django.core.exceptions import ValidationError
from .models import Game, Ticket, Winner, Gift
from .serializers import GameSerializer, TicketSerializer, WinnerSerializer, GiftSerializer
from cores.exceptions import GameRuleViolationError, InsufficientQuotaError, AgentLimitExceededError
from cores.constants import GAME_RULES, GIFT_RANGES, AGENT_LIMITS
from quotas.models import Quota
from users.permessions import IsAdminOrSupervisor, IsAdminOrAgent, IsAdmin
from analytics.models import GiftClaim, GiftStockHistory

logger = logging.getLogger(__name__)

# quatro plus game
class GameViewSet(viewsets.ModelViewSet):
    queryset = Game.objects.all()
    serializer_class = GameSerializer
    permission_classes = [IsAuthenticated, IsAdmin]

    @action(detail=True, methods=['post'])
    def draw_numbers(self, request, pk=None):
        game = self.get_object()
        if game.status == 'completed':
            return Response({'error': 'Game already completed'}, status=status.HTTP_400_BAD_REQUEST)
        if not hasattr(game, 'ticket'):
            return Response({'error': 'Game has no ticket'}, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            game.draw_numbers()

        serializer = self.get_serializer(game)
        return Response(serializer.data)

class TicketViewSet(viewsets.ModelViewSet):
    queryset = Ticket.objects.all()
    serializer_class = TicketSerializer
    permission_classes = [IsAuthenticated, IsAdminOrAgent]

    def get_queryset(self):
        user = self.request.user
        if user.role == 'AGENT':
            return Ticket.objects.filter(agent=user)
        return Ticket.objects.all()

    @action(detail=False, methods=['get'])
    def check_external_ticket(self, request):
        external_ticket_number = request.query_params.get('external_ticket_number')
        if not external_ticket_number:
            return Response({'error': 'external_ticket_number required'}, status=status.HTTP_400_BAD_REQUEST)
        exists = Ticket.objects.filter(external_ticket_number=external_ticket_number).exists()
        return Response({'exists': exists})

    def perform_create(self, serializer):
        agent = self.request.user
        request_data = self.request.data
        logger.info(f"Ticket creation attempt by agent {agent.username} (ID: {agent.id}). Request data: {request_data}")

        # Check agent limits
        today_tickets = Ticket.objects.filter(agent=agent, created_at__date=timezone.now().date()).count()
        if today_tickets >= AGENT_LIMITS['daily_ticket_capacity']:
            logger.warning(f"Daily ticket limit exceeded for agent {agent.username}. Current count: {today_tickets}")
            raise serializers.ValidationError("Daily ticket limit exceeded")

        # Create a new game for this ticket
        today = timezone.now().date()
        game = Game.objects.create(game_date=today)

        try:
            serializer.save(agent=agent, game=game)
            logger.info(f"Ticket created successfully for agent {agent.username}. External ticket number: {request_data.get('external_ticket_number')}")
        except IntegrityError as e:
            logger.error(f"IntegrityError during ticket creation for agent {agent.username}: {str(e)}. Request data: {request_data}")
            raise serializers.ValidationError("Ticket with this external ticket number already exists.")
        except ValidationError as e:
            logger.error(f"ValidationError during ticket creation for agent {agent.username}: {e.message_dict}. Request data: {request_data}")
            raise serializers.ValidationError(e.message_dict)

    @action(detail=True, methods=['post'])
    def play(self, request, pk=None):
        ticket = self.get_object()

        # Since game is drawn immediately on ticket creation, just return the result
        try:
            winner = Winner.objects.get(ticket=ticket)
            has_won = True
            gift = winner.gift.name if winner.gift else None
        except Winner.DoesNotExist:
            has_won = False
            gift = None

        return Response({
            'drawn_numbers': ticket.game.drawn_numbers,
            'has_won': has_won,
            'gift': gift
        })

class GiftViewSet(viewsets.ModelViewSet):
    queryset = Gift.objects.all()
    serializer_class = GiftSerializer
    permission_classes = [IsAuthenticated, IsAdminOrAgent]

class WinnerViewSet(viewsets.ModelViewSet):
    queryset = Winner.objects.all()
    serializer_class = WinnerSerializer
    permission_classes = [IsAuthenticated, IsAdmin]

    @action(detail=True, methods=['post'])
    def claim_gift(self, request, pk=None):
        winner = self.get_object()
        if winner.gift_claimed:
            return Response({'error': 'Gift already claimed'}, status=status.HTTP_400_BAD_REQUEST)
        if not winner.gift:
            return Response({'error': 'No gift assigned'}, status=status.HTTP_400_BAD_REQUEST)
        # Since gift is claimed on assignment, this action is now optional for updating claimed_at if needed
        # But stock is already decremented, so no changes here
        winner.claimed_at = timezone.now()
        winner.save()

        # Track claim in analytics (even though already claimed)
        GiftClaim.objects.create(
            winner=winner,
            claimed_at=winner.claimed_at,
            gift_name=winner.gift.name,
            gift_range=winner.gift.range
        )

        serializer = self.get_serializer(winner)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def unclaimed(self, request):
        unclaimed = Winner.objects.filter(gift_claimed=False)
        serializer = self.get_serializer(unclaimed, many=True)
        return Response(serializer.data)

# classic Quatro game normal quattro with order and all the numbers should match