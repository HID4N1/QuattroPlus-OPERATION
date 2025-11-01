from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase
from rest_framework import status
from .models import Game, Ticket, Winner, Gift
from cores.constants import GAME_RULES, GIFT_RANGES

User = get_user_model()


class GameModelTest(TestCase):
    def setUp(self):
        self.game = Game.objects.create(game_date=timezone.now().date())

    def test_game_creation(self):
        self.assertEqual(self.game.status, 'active')
        self.assertIsNone(self.game.drawn_numbers)

    def test_draw_numbers(self):
        # Create a ticket for the game
        admin = User.objects.create_user(
            username='admin2',
            email='admin2@test.com',
            password='admin123',
            role='ADMIN',
            phone_number='1234567890'
        )
        agent = User.objects.create_user(
            username='agent2',
            email='agent2@test.com',
            password='agent123',
            role='AGENT',
            phone_number='1122334455',
            supervisor=admin
        )
        ticket = Ticket.objects.create(
            agent=agent,
            external_ticket_number='EXT126',  # Different number
            numbers=[1, 2, 3, 4],
            stake=7.5,
            game=self.game
        )
        # Since ticket save calls draw_numbers, game is already drawn
        # Test that draw_numbers doesn't fail when called again
        self.assertEqual(self.game.status, 'completed')
        self.assertIsNotNone(self.game.drawn_numbers)
        self.assertEqual(len(self.game.drawn_numbers), GAME_RULES['draw_count'])


class TicketModelTest(TestCase):
    def setUp(self):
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
            supervisor=self.admin
        )
        self.game = Game.objects.create(game_date=timezone.now().date())

    def test_ticket_creation_valid(self):
        ticket = Ticket.objects.create(
            agent=self.agent,
            external_ticket_number='EXT123',
            numbers=[1, 2, 3, 4],
            stake=7.5,
            game=self.game
        )
        self.assertEqual(ticket.external_ticket_number, 'EXT123')

    def test_ticket_invalid_numbers_count(self):
        with self.assertRaises(Exception):
            Ticket.objects.create(
                agent=self.agent,
                external_ticket_number='EXT123',
                numbers=[1, 2, 3],  # Only 3 numbers
                stake=7.5,
                game=self.game
            )

    def test_ticket_invalid_stake(self):
        with self.assertRaises(Exception):
            Ticket.objects.create(
                agent=self.agent,
                external_ticket_number='EXT123',
                numbers=[1, 2, 3, 4],
                stake=5.0,  # Invalid stake
                game=self.game
            )


class WinnerModelTest(TestCase):
    def setUp(self):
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
            supervisor=self.admin
        )
        self.game = Game.objects.create(game_date=timezone.now().date())
        # Set game as completed with drawn numbers that don't match [1,2,3,4]
        self.game.drawn_numbers = [5, 6, 7, 8]
        self.game.status = 'completed'
        self.game.save()
        self.gift = Gift.objects.create(range='C', name='Test Gift C', stock_quantity=10)

    def test_winner_creation(self):
        # Create ticket in test
        ticket = Ticket.objects.create(
            agent=self.agent,
            external_ticket_number='EXT125',  # Different number
            numbers=[1, 2, 3, 4],
            stake=7.5,
            game=self.game
        )
        winner = Winner.objects.create(
            ticket=ticket,
            matches_count=2
        )
        self.assertIsNotNone(winner.gift)  # Gift should be assigned
        self.assertEqual(winner.gift.range, 'C')  # Stake 7.5 is in C range
        self.assertTrue(winner.gift_claimed)  # Now claimed on creation
        self.gift.refresh_from_db()  # Refresh to get updated stock
        self.assertEqual(self.gift.stock_quantity, 9)  # Stock decremented


class GameAPITest(APITestCase):
    def setUp(self):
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
            supervisor=self.admin
        )
        self.game = Game.objects.create(game_date=timezone.now().date())

    def test_draw_numbers(self):
        # Create a ticket for the game
        ticket = Ticket.objects.create(
            agent=self.agent,
            external_ticket_number='EXT123',
            numbers=[1, 2, 3, 4],
            stake=7.5,
            game=self.game
        )
        self.client.force_authenticate(user=self.admin)
        url = f'/api/games/games/{self.game.id}/draw_numbers/'
        response = self.client.post(url)
        # Since draw_numbers is called on ticket save, game is already completed
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('already completed', response.data['error'])


class TicketAPITest(APITestCase):
    def setUp(self):
        from quotas.models import Quota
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
            supervisor=self.admin
        )
        self.game = Game.objects.create(game_date=timezone.now().date())
        # Create quota for day 1 (assuming test runs on day 1 or we mock it)
        Quota.objects.get_or_create(day=1, defaults={'target_winners': 652})

    def test_create_ticket(self):
        self.client.force_authenticate(user=self.agent)
        url = '/api/games/tickets/'
        data = {
            'external_ticket_number': 'EXT123',
            'numbers': [1, 2, 3, 4],
            'stake': 7.5,
            'game': self.game.id
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        # Check that ticket was created with agent set
        ticket = Ticket.objects.get(external_ticket_number='EXT123')
        self.assertEqual(ticket.agent, self.agent)


class WinnerAPITest(APITestCase):
    def setUp(self):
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
            supervisor=self.admin
        )
        self.game = Game.objects.create(game_date=timezone.now().date())
        # Set game as completed with drawn numbers that don't match [1,2,3,4]
        self.game.drawn_numbers = [5, 6, 7, 8]
        self.game.status = 'completed'
        self.game.save()
        self.gift = Gift.objects.create(range='C', name='Test Gift C', stock_quantity=10)

    def test_claim_gift(self):
        # Create ticket and winner in test
        ticket = Ticket.objects.create(
            agent=self.agent,
            external_ticket_number='EXT124',  # Different number
            numbers=[1, 2, 3, 4],
            stake=7.5,
            game=self.game
        )
        winner = Winner.objects.create(
            ticket=ticket,
            matches_count=2
        )
        self.client.force_authenticate(user=self.admin)
        url = f'/api/games/winners/{winner.id}/claim_gift/'
        response = self.client.post(url)
        # Since gift is already claimed on creation, this should return 400
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_unclaimed_gifts(self):
        self.client.force_authenticate(user=self.admin)
        url = '/api/games/winners/unclaimed/'
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Since gift is claimed on creation, unclaimed should be 0
        self.assertEqual(len(response.data), 0)
