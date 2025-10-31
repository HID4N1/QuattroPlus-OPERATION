from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework import status
from .models import Quota
from .utils import redistribute_quotas, get_current_status, get_campaign_projection, calculate_gift_ratios, manual_redistribute, adjust_day_quota, ensure_total_winners
from cores.constants import TOTAL_CAMPAIGN_WINNERS, INITIAL_QUOTA_TARGETS, GIFT_RANGES
from games.models import Winner, Ticket, Game
from django.utils import timezone
import datetime

User = get_user_model()

class QuotaModelTest(TestCase):
    def setUp(self):
        Quota.initialize_quotas()

    def test_initialize_quotas(self):
        quotas = Quota.objects.all().order_by('day')
        self.assertEqual(quotas.count(), 12)
        total_targets = sum(q.target_winners for q in quotas)
        self.assertEqual(total_targets, TOTAL_CAMPAIGN_WINNERS)

    def test_quota_properties(self):
        day1 = Quota.objects.get(day=1)
        day1.status = 'active'
        day1.actual_winners = 600
        day1.save()
        self.assertTrue(day1.is_active)
        self.assertFalse(day1.is_completed)
        self.assertEqual(day1.unused_quotas, 52)  # 652 - 600

        day1.actual_winners = 700
        day1.save()
        self.assertTrue(day1.is_completed)
        self.assertEqual(day1.unused_quotas, 0)

    def test_redistribute_quotas(self):
        # Simulate underperformance on day 1
        day1 = Quota.objects.get(day=1)
        day1.actual_winners = day1.target_winners - 50
        day1.save()

        redistribute_quotas()

        total_targets = sum(q.target_winners for q in Quota.objects.all())
        self.assertEqual(total_targets, TOTAL_CAMPAIGN_WINNERS)

    def test_redistribute_no_unused(self):
        # All days meet or exceed targets
        for q in Quota.objects.all():
            q.actual_winners = q.target_winners + 10
            q.save()

        redistribute_quotas()

        # Targets should remain unchanged
        for q in Quota.objects.all():
            self.assertEqual(q.target_winners, INITIAL_QUOTA_TARGETS[q.day])

    def test_redistribute_partial(self):
        # Only day 1 has unused, redistribute to days 2-12
        day1 = Quota.objects.get(day=1)
        unused = 50
        day1.actual_winners = day1.target_winners - unused
        day1.save()

        redistribute_quotas()

        total_targets = sum(q.target_winners for q in Quota.objects.all())
        self.assertEqual(total_targets, TOTAL_CAMPAIGN_WINNERS)

        # Future days should have increased targets
        future_quotas = Quota.objects.filter(day__gt=1)
        increased = any(q.target_winners > INITIAL_QUOTA_TARGETS[q.day] for q in future_quotas)
        self.assertTrue(increased)

    def test_update_actual_winners(self):
        # Create mock game and winners for day 1
        game = Game.objects.create(game_date=timezone.now().date().replace(day=1))
        # Create a user for the ticket
        user = User.objects.create_user(username='testagent', password='pass', role='AGENT', phone_number='1234567890')
        ticket = Ticket.objects.create(
            agent=user,
            external_ticket_number='12345',
            numbers=[1, 2, 3, 4],
            stake=10.0,
            game=game
        )
        Winner.objects.create(ticket=ticket, matches_count=2)

        day1 = Quota.objects.get(day=1)
        day1.update_actual_winners()
        self.assertEqual(day1.actual_winners, 1)

class QuotaUtilsTest(TestCase):
    def setUp(self):
        Quota.initialize_quotas()

    def test_calculate_gift_ratios(self):
        # Create mock winners with different stakes
        game = Game.objects.create(game_date=timezone.now().date())
        user = User.objects.create_user(username='testagent2', password='pass', role='AGENT', phone_number='1234567891')
        ticket_a = Ticket.objects.create(
            agent=user,
            external_ticket_number='12346',
            numbers=[1, 2, 3, 4],
            stake=60.0,
            game=game
        )
        ticket_b = Ticket.objects.create(
            agent=user,
            external_ticket_number='12347',
            numbers=[5, 6, 7, 8],
            stake=30.0,
            game=game
        )
        ticket_c = Ticket.objects.create(
            agent=user,
            external_ticket_number='12348',
            numbers=[1, 2, 3, 4],
            stake=10.0,
            game=game
        )
        Winner.objects.create(ticket=ticket_a, matches_count=2)
        Winner.objects.create(ticket=ticket_b, matches_count=2)
        Winner.objects.create(ticket=ticket_c, matches_count=2)

        ratios = calculate_gift_ratios()
        self.assertAlmostEqual(ratios['A'], 1/3, places=2)
        self.assertAlmostEqual(ratios['B'], 1/3, places=2)
        self.assertAlmostEqual(ratios['C'], 1/3, places=2)

    def test_manual_redistribute(self):
        day1 = Quota.objects.get(day=1)
        day2 = Quota.objects.get(day=2)
        day1.actual_winners = day1.target_winners - 20
        day1.save()

        manual_redistribute(1, [2], [20])

        day2.refresh_from_db()
        self.assertEqual(day2.target_winners, INITIAL_QUOTA_TARGETS[2] + 20)
        self.assertTrue(day2.is_adjusted)

    def test_adjust_day_quota(self):
        day1 = Quota.objects.get(day=1)
        adjust_day_quota(1, 700)
        day1.refresh_from_db()
        self.assertEqual(day1.target_winners, 700)
        self.assertTrue(day1.is_adjusted)

    def test_ensure_total_winners(self):
        # Modify targets to not sum to 5500
        for q in Quota.objects.all():
            q.target_winners += 10
            q.save()

        ensure_total_winners()

        total_targets = sum(q.target_winners for q in Quota.objects.all())
        self.assertEqual(total_targets, TOTAL_CAMPAIGN_WINNERS)

    def test_get_current_status(self):
        status_data = get_current_status()
        self.assertEqual(len(status_data), 12)
        self.assertIn('day', status_data[0])
        self.assertIn('target', status_data[0])
        self.assertIn('actual', status_data[0])

    def test_get_campaign_projection(self):
        projection = get_campaign_projection()
        self.assertEqual(len(projection), 12)
        self.assertIn('day', projection[0])
        self.assertIn('target', projection[0])
        self.assertIn('unused', projection[0])

class QuotaAPITest(APITestCase):
    def setUp(self):
        self.admin_user = User.objects.create_user(username='admin', password='pass', role='ADMIN', phone_number='1234567890')
        self.supervisor_user = User.objects.create_user(username='supervisor', password='pass', role='SUPERVISOR', phone_number='1234567891')
        self.agent_user = User.objects.create_user(username='agent', password='pass', role='AGENT', phone_number='1234567892')
        Quota.initialize_quotas()

    def test_current_status_authenticated(self):
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.get('/api/quotas/current-status/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 12)

    def test_current_status_unauthenticated(self):
        response = self.client.get('/api/quotas/current-status/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_redistribute_admin(self):
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.post('/api/quotas/redistribute/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_redistribute_agent_forbidden(self):
        self.client.force_authenticate(user=self.agent_user)
        response = self.client.post('/api/quotas/redistribute/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_campaign_projection(self):
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.get('/api/quotas/campaign-projection/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 12)

    def test_adjust_day(self):
        self.client.force_authenticate(user=self.admin_user)
        data = {'target_winners': 800}
        response = self.client.patch('/api/quotas/day/1/adjust/', data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        day1 = Quota.objects.get(day=1)
        self.assertEqual(day1.target_winners, 800)
        self.assertTrue(day1.is_adjusted)

    def test_adjust_day_invalid(self):
        self.client.force_authenticate(user=self.admin_user)
        data = {'target_winners': 800}
        response = self.client.patch('/api/quotas/day/13/adjust/', data)  # Invalid day
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_adjust_day_missing_data(self):
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.patch('/api/quotas/day/1/adjust/', {})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_auto_redistribute(self):
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.post('/api/quotas/auto-redistribute/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_redistribute_supervisor_allowed(self):
        self.client.force_authenticate(user=self.supervisor_user)
        response = self.client.post('/api/quotas/redistribute/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_campaign_projection_supervisor(self):
        self.client.force_authenticate(user=self.supervisor_user)
        response = self.client.get('/api/quotas/campaign-projection/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
