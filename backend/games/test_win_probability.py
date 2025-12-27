from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from .models import Game, Ticket, Winner, Gift
from quotas.models import Quota
from users.models import PointOfSale

User = get_user_model()


class WinProbabilityTestCase(TestCase):
    """Test cases for win probability functionality."""

    def setUp(self):
        self.today = timezone.now().date()
        self.pos = PointOfSale.objects.create(name="Test POS", address="Test Address")
        self.admin = User.objects.create_user(
            username='admin',
            email='admin@test.com',
            password='admin123',
            role='ADMIN',
            phone_number='1234567890'
        )
        self.agent = User.objects.create_user(
            username='agent',
            email='agent@test.com',
            password='agent123',
            role='AGENT',
            phone_number='1122334455',
            supervisor=self.admin,
            point_of_sale=self.pos
        )

    def test_win_probability_100_percent_all_players_win(self):
        """Test that all players are winners when win_probability is 100%."""
        # Create quota with 100% win probability
        quota = Quota.objects.create(
            day=self.today,
            target=10,
            target_a=5,
            target_b=3,
            target_c=2,
            win_probability=100.00
        )
        # Create gifts with sufficient stock
        gift_a = Gift.objects.create(range='A', name="Gift A", stock_quantity=10)
        gift_b = Gift.objects.create(range='B', name="Gift B", stock_quantity=10)
        gift_c = Gift.objects.create(range='C', name="Gift C", stock_quantity=10)

        # Create multiple tickets with different stakes
        tickets = []
        stakes = [20.0, 15.0, 10.0, 20.0, 15.0]  # Mix of ranges
        for i, stake in enumerate(stakes):
            game = Game.objects.create(game_date=self.today)
            ticket = Ticket.objects.create(
                agent=self.agent,
                external_ticket_number=f'TEST{i}',
                numbers=[1, 2, 3, 4],
                stake=stake,
                game=game,
                pos=self.pos
            )
            tickets.append(ticket)

        # Check that all tickets have winners
        winners_count = Winner.objects.filter(ticket__in=tickets).count()
        self.assertEqual(winners_count, len(tickets), "All players should be winners when win_probability is 100%")

        # Verify quota actuals are updated
        quota.refresh_from_db()
        self.assertEqual(quota.actual, len(tickets))
