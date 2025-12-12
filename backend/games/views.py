import logging
import tempfile
import os
from rest_framework import viewsets, status, serializers
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from django.db import transaction, IntegrityError
from django.core.exceptions import ValidationError
from .models import Game, Ticket, Winner, Gift
from .serializers import GameSerializer, TicketSerializer, WinnerSerializer, GiftSerializer
from .ocr_utils import extract_ticket_data
from cores.constants import GAME_RULES, GIFT_RANGES, AGENT_LIMITS
from quotas.models import Quota
from users.permessions import  IsAdminOrAgent, IsAdmin
from analytics.models import GiftClaim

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

        try:
            # Check agent limits
            today_tickets = Ticket.objects.filter(agent=agent, created_at__date=timezone.now().date()).count()
            if today_tickets >= AGENT_LIMITS['daily_ticket_capacity']:
                logger.warning(f"Daily ticket limit exceeded for agent {agent.username}. Current count: {today_tickets}")
                raise serializers.ValidationError({"error": "Daily ticket limit exceeded"})

            # Create a new game for this ticket
            today = timezone.now().date()
            game = Game.objects.create(game_date=today)

            # Prepare data for saving - include OCR extracted fields
            save_data = {
                'agent': agent,
                'game': game,
                'CRC': request_data.get('CRC', ''),
                'Detaillant': request_data.get('Detaillant', '')
            }
            


            # Handle image storage if provided
            if 'image' in self.request.FILES:
                image_file = self.request.FILES['image']
                external_ticket_number = request_data.get('external_ticket_number', '')
                if external_ticket_number:
                    # Store the image file directly - Django's ImageField will handle the storage
                    save_data['image'] = image_file
                    logger.info(f"Image file prepared for ticket {external_ticket_number}: {image_file.name}")

            # Save the ticket - this will trigger validation and game draw
            serializer.save(**save_data)
            logger.info(f"Ticket created successfully for agent {agent.username}. External ticket number: {request_data.get('external_ticket_number')}")
            logger.info(f"Ticket CRC: {save_data.get('CRC')}, Detaillant: {save_data.get('Detaillant')}")

        except serializers.ValidationError as e:
            # Re-raise validation errors as-is (they become 400 responses)
            logger.warning(f"Validation error during ticket creation for agent {agent.username}: {e.detail}. Request data: {request_data}")
            raise
        except IntegrityError as e:
            logger.error(f"IntegrityError during ticket creation for agent {agent.username}: {str(e)}. Request data: {request_data}")
            raise serializers.ValidationError({"external_ticket_number": "Ticket with this external ticket number already exists."})
        except Exception as e:
            # Catch any other unexpected errors and return 500
            logger.error(f"Unexpected error during ticket creation for agent {agent.username}: {str(e)}. Request data: {request_data}", exc_info=True)
            raise serializers.ValidationError({"error": "An unexpected error occurred while creating the ticket. Please try again."})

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
            'winning_numbers': ticket.winning_numbers,
            'has_won': has_won,
            'gift': gift
        })


    @action(detail=False, methods=['post'])
    def extract_ticket_data(self, request):
        logger.info("extract_ticket_data action called")
        if 'image' not in request.FILES:
            logger.error("No image file provided in request")
            return Response({'error': 'No image file provided'}, status=status.HTTP_400_BAD_REQUEST)

        image_file = request.FILES['image']
        logger.info(f"Image file received: {image_file.name}, size: {image_file.size}")

        try:
            # Save the uploaded file temporarily for OCR processing
            with tempfile.NamedTemporaryFile(delete=False, suffix='.jpg') as temp_file:
                for chunk in image_file.chunks():
                    temp_file.write(chunk)
                temp_file_path = temp_file.name
            logger.info(f"Temporary file created at: {temp_file_path}")

            # Extract data using OCR
            extracted_data = extract_ticket_data(temp_file_path)
            logger.info(f"OCR extracted data: {extracted_data}")


            # Note: Image storage is handled during ticket creation, not during OCR extraction
            # The image will be stored when a ticket is created with the extracted data

            # Clean up temp file
            os.unlink(temp_file_path)
            logger.info("Temporary file cleaned up")

            return Response(extracted_data)

        except Exception as e:
            logger.error(f"OCR processing failed: {str(e)}")
            return Response({'error': 'Failed to process image'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)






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
