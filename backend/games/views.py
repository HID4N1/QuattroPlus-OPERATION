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
from users.permessions import IsAdminOrSupervisor
from analytics.models import GiftClaim, GiftStockHistory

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
            potential_winners = []
            for ticket in tickets:
                matches = len(set(ticket.numbers) & set(game.drawn_numbers))
                if matches >= GAME_RULES['min_matches']:
                    potential_winners.append(ticket)

            # Check quota before creating winners
            today = timezone.now().date()
            try:
                quota = Quota.objects.get(day=today.day)
                if quota.actual_winners + len(potential_winners) > quota.target_winners:
                    raise InsufficientQuotaError(f"Daily quota would be exceeded by {quota.actual_winners + len(potential_winners) - quota.target_winners} winners")
            except Quota.DoesNotExist:
                # For testing, create quota if not exists
                if 1 <= today.day <= 12:
                    quota = Quota.objects.get_or_create(day=today.day, defaults={'target_winners': 652})[0]
                else:
                    quota = Quota.objects.get_or_create(day=1, defaults={'target_winners': 652})[0]

            for ticket in potential_winners:
                matches = len(set(ticket.numbers) & set(game.drawn_numbers))
                # Create winner
                Winner.objects.create(
                    ticket=ticket,
                    matches_count=matches
                )

                # Update quota for the day
                quota.actual_winners += 1
                quota.save()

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
            raise serializers.ValidationError("Daily ticket limit exceeded")

        # Get or create today's game
        today = timezone.now().date()
        game, created = Game.objects.get_or_create(game_date=today)

        try:
            serializer.save(agent=agent, game=game)
        except IntegrityError:
            raise serializers.ValidationError("Ticket with this external ticket number already exists.")
        except ValidationError as e:
            raise serializers.ValidationError(e.message_dict)

    @action(detail=True, methods=['post'])
    def play(self, request, pk=None):
        ticket = self.get_object()
        today = timezone.now().date()

        # Get or create today's game
        game, created = Game.objects.get_or_create(game_date=today)

        with transaction.atomic():
            # Draw numbers if not already drawn
            if game.status != 'completed':
                game.draw_numbers()

            # Check if this ticket won, and create winner if not exists and quota allows
            try:
                winner = Winner.objects.get(ticket=ticket)
                has_won = True
                gift = winner.gift.name if winner.gift else None
            except Winner.DoesNotExist:
                # Check if ticket matches drawn numbers (order-independent matching)
                matches = len(set(ticket.numbers) & set(game.drawn_numbers))
                if matches >= GAME_RULES['min_matches']:
                    # Check quota
                    try:
                        quota = Quota.objects.get(day=today.day)
                        if quota.actual_winners >= quota.target_winners:
                            raise InsufficientQuotaError("Daily quota exceeded")
                    except Quota.DoesNotExist:
                        # For testing, create quota if not exists
                        if 1 <= today.day <= 12:
                            quota = Quota.objects.get_or_create(day=today.day, defaults={'target_winners': 652})[0]
                        else:
                            quota = Quota.objects.get_or_create(day=1, defaults={'target_winners': 652})[0]

                    # Create winner
                    winner = Winner.objects.create(ticket=ticket, matches_count=matches)
                    # Update quota
                    quota.actual_winners += 1
                    quota.save()
                    has_won = True
                    gift = winner.gift.name if winner.gift else None
                else:
                    has_won = False
                    gift = None

        return Response({
            'drawn_numbers': game.drawn_numbers,
            'has_won': has_won,
            'gift': gift
        })

class GiftViewSet(viewsets.ModelViewSet):
    queryset = Gift.objects.all()
    serializer_class = GiftSerializer
    permission_classes = [IsAuthenticated]

class WinnerViewSet(viewsets.ModelViewSet):
    queryset = Winner.objects.all()
    serializer_class = WinnerSerializer
    permission_classes = [IsAuthenticated, IsAdminOrSupervisor]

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
