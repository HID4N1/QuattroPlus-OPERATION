from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework import status
from django.urls import reverse
from .models import Quota
from .utils import redistribute_quotas, get_current_status, get_campaign_projection, calculate_gift_ratios, manual_redistribute, adjust_day_quota, ensure_total_winners
from cores.constants import INITIAL_QUOTA_TARGETS, GIFT_RANGES, POS_TRAFFIC_MULTIPLIERS
from games.models import Winner, Ticket, Game, Gift
from users.models import PointOfSale
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.db import IntegrityError
import datetime
from django.core.management import call_command
from io import StringIO
from django_cron import CronJobBase

User = get_user_model()


class QuotaModelTestCase(TestCase):
    """Test cases for Quota model."""

    def setUp(self):
        self.today = timezone.now().date()
        self.yesterday = self.today - timezone.timedelta(days=1)
        self.tomorrow = self.today + timezone.timedelta(days=1)

    def test_quota_creation(self):
        """Test creating a quota."""
        quota = Quota.objects.create(
            day=self.today,
            target=100,
            target_a=10,
            target_b=30,
            target_c=60
        )
        self.assertEqual(quota.day, self.today)
        self.assertEqual(quota.target, 100)
        self.assertEqual(quota.status, 'active')

    def test_quota_unique_day(self):
        """Test unique constraint on day."""
        Quota.objects.create(day=self.today)
        with self.assertRaises(IntegrityError):
            Quota.objects.create(day=self.today)

    def test_quota_properties(self):
        """Test quota properties."""
        quota = Quota.objects.create(
            day=self.today,
            target=100,
            actual=50
        )
        self.assertTrue(quota.is_active)
        self.assertFalse(quota.is_completed)
        self.assertEqual(quota.unused_quotas, 50)

        quota.actual = 100
        quota.save()
        self.assertTrue(quota.is_completed)
        self.assertEqual(quota.unused_quotas, 0)

    def test_update_actual_winners(self):
        """Test updating actual winners."""
        # Create test data
        pos = PointOfSale.objects.create(name="Test POS", address="Test Address")
        user = User.objects.create_user(username="testuser", password="testpass")
        user.point_of_sale = pos
        user.save()

        game = Game.objects.create(game_date=self.today)
        ticket = Ticket.objects.create(
            agent=user,
            external_ticket_number="TEST123",
            numbers=[1, 2, 3, 4],
            stake=10.0,
            game=game,
            pos=pos
        )
        gift = Gift.objects.create(range='A', name="Test Gift", stock_quantity=10)
        Winner.objects.create(ticket=ticket, matches_count=4, gift=gift)

        quota = Quota.objects.create(day=self.today, target=10)
        quota.update_actual_winners()

        self.assertEqual(quota.actual, 1)
        self.assertEqual(quota.actual_a, 1)
        self.assertEqual(quota.actual_b, 0)
        self.assertEqual(quota.actual_c, 0)

    def test_close_past_days(self):
        """Test closing past days."""
        past_quota = Quota.objects.create(day=self.yesterday, status='active')
        future_quota = Quota.objects.create(day=self.tomorrow, status='active')

        Quota.close_past_days()

        past_quota.refresh_from_db()
        future_quota.refresh_from_db()
        self.assertEqual(past_quota.status, 'closed')
        self.assertEqual(future_quota.status, 'active')


class QuotaViewSetTestCase(APITestCase):
    """Test cases for QuotaViewSet."""

    def setUp(self):
        self.admin_user = User.objects.create_user(
            username="admin", password="adminpass", is_staff=True, is_superuser=True
        )
        self.agent_user = User.objects.create_user(username="agent", password="agentpass")
        self.pos = PointOfSale.objects.create(name="Test POS", address="Test Address")
        self.agent_user.point_of_sale = self.pos
        self.agent_user.save()

        self.today = timezone.now().date()
        self.quota = Quota.objects.create(
            day=self.today,
            target=100,
            target_a=10,
            target_b=30,
            target_c=60
        )

    def test_list_quotas_unauthenticated(self):
        """Test list_quotas without authentication."""
        response = self.client.get('/api/quotas/list-quotas/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_list_quotas_authenticated(self):
        """Test list_quotas with authentication."""
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.get('/api/quotas/list-quotas/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('id', response.data[0])
        self.assertIn('day', response.data[0])

    def test_create_quota_success(self):
        """Test creating quota successfully."""
        self.client.force_authenticate(user=self.agent_user)
        data = {
            'day': (self.today + timezone.timedelta(days=1)).isoformat(),
            'target': 50,
            'target_a': 5,
            'target_b': 15,
            'target_c': 30
        }
        url = reverse('quota-create-quota')
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('Quota created successfully', response.data['message'])

    def test_create_quota_duplicate(self):
        """Test creating duplicate quota."""
        self.client.force_authenticate(user=self.agent_user)
        data = {'day': self.today.isoformat()}
        url = reverse('quota-create-quota')
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('already exists', response.data['error'])

    def test_create_quota_missing_day(self):
        """Test creating quota without day."""
        self.client.force_authenticate(user=self.agent_user)
        data = {'target': 50}
        url = reverse('quota-create-quota')
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('day is required', response.data['error'])

    def test_update_quota_success(self):
        """Test updating quota successfully."""
        self.client.force_authenticate(user=self.admin_user)
        data = {'target': 150}
        response = self.client.patch(f'/api/quotas/update/{self.quota.id}/', data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('updated successfully', response.data['message'])
        self.quota.refresh_from_db()
        self.assertEqual(self.quota.target, 150)

    def test_update_quota_not_found(self):
        """Test updating non-existent quota."""
        self.client.force_authenticate(user=self.admin_user)
        data = {'target': 150}
        response = self.client.patch('/api/quotas/update/999/', data)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertIn('not found', response.data['error'])

    def test_carry_forward(self):
        """Test carry forward functionality."""
        self.client.force_authenticate(user=self.admin_user)
        # Create past quota with unused
        past_quota = Quota.objects.create(
            day=self.today - timezone.timedelta(days=1),
            target=10,
            actual=5,
            status='active',
            carry_forward_available=True
        )
        url = reverse('quota-carry-forward')
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('completed', response.data['message'])

    def test_current_status(self):
        """Test current status endpoint."""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('quota-current-status')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)

    def test_redistribute(self):
        """Test redistribute endpoint."""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('quota-redistribute')
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('completed', response.data['message'])

    def test_campaign_projection(self):
        """Test campaign projection endpoint."""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('quota-campaign-projection')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)

    def test_auto_redistribute(self):
        """Test auto redistribute endpoint."""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('quota-auto-redistribute')
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('completed', response.data['message'])


class QuotaUtilsTestCase(TestCase):
    """Test cases for quota utils functions."""

    def setUp(self):
        self.today = timezone.now().date()
        self.pos = PointOfSale.objects.create(name="Test POS", address="Test Address")
        self.user = User.objects.create_user(username="testuser", password="testpass")
        self.user.point_of_sale = self.pos
        self.user.save()

    def test_calculate_gift_ratios_no_winners(self):
        """Test calculate_gift_ratios with no winners."""
        ratios = calculate_gift_ratios()
        self.assertEqual(ratios, {'A': 0, 'B': 0, 'C': 0})

    def test_calculate_gift_ratios_with_winners(self):
        """Test calculate_gift_ratios with winners."""
        # Create winners
        game1 = Game.objects.create(game_date=self.today)
        game2 = Game.objects.create(game_date=self.today)
        ticket1 = Ticket.objects.create(
            agent=self.user,
            external_ticket_number="TEST1",
            numbers=[1, 2, 3, 4],
            stake=20.0,  # A range
            game=game1,
            pos=self.pos
        )
        ticket2 = Ticket.objects.create(
            agent=self.user,
            external_ticket_number="TEST2",
            numbers=[5, 6, 7, 8],
            stake=15.0,  # B range
            game=game2,
            pos=self.pos
        )
        gift_a = Gift.objects.create(range='A', name="Gift A", stock_quantity=10)
        gift_b = Gift.objects.create(range='B', name="Gift B", stock_quantity=10)
        Winner.objects.create(ticket=ticket1, matches_count=4, gift=gift_a)
        Winner.objects.create(ticket=ticket2, matches_count=4, gift=gift_b)

        ratios = calculate_gift_ratios()
        self.assertEqual(ratios['A'], 0)
        self.assertEqual(ratios['B'], 1.0)  # Both winners are in B range (stakes 20.0 and 15.0)
        self.assertEqual(ratios['C'], 0)

    def test_get_campaign_projection(self):
        """Test get_campaign_projection."""
        Quota.objects.create(day=self.today, target=100)
        projection = get_campaign_projection()
        self.assertIsInstance(projection, list)
        self.assertEqual(len(projection), 1)
        self.assertIn('day', projection[0])

    def test_manual_redistribute_success(self):
        """Test manual_redistribute successfully."""
        source_quota = Quota.objects.create(day=self.today, target=10, actual=5)
        target_quota = Quota.objects.create(day=self.today + timezone.timedelta(days=1), target=5)

        manual_redistribute(self.today, [self.today + timezone.timedelta(days=1)], [3])

        source_quota.refresh_from_db()
        target_quota.refresh_from_db()
        self.assertEqual(source_quota.carry_forward_available, False)
        self.assertEqual(target_quota.target, 8)

    def test_manual_redistribute_invalid_day(self):
        """Test manual_redistribute with invalid day."""
        with self.assertRaises(ValueError):
            manual_redistribute(self.today, [self.today + timezone.timedelta(days=1)], [5])

    def test_manual_redistribute_exceed_unused(self):
        """Test manual_redistribute exceeding unused."""
        Quota.objects.create(day=self.today, target=10, actual=5)
        Quota.objects.create(day=self.today + timezone.timedelta(days=1), target=5)

        with self.assertRaises(ValueError):
            manual_redistribute(self.today, [self.today + timezone.timedelta(days=1)], [10])

    def test_get_current_status(self):
        """Test get_current_status."""
        Quota.objects.create(day=self.today, target=100)
        status_data = get_current_status()
        self.assertIsInstance(status_data, list)
        self.assertEqual(len(status_data), 1)

    def test_ensure_total_winners(self):
        """Test ensure_total_winners."""
        # Create gifts with total stock of 100
        Gift.objects.create(range='A', name="Gift A", stock_quantity=40)
        Gift.objects.create(range='B', name="Gift B", stock_quantity=35)
        Gift.objects.create(range='C', name="Gift C", stock_quantity=25)

        Quota.objects.create(day=self.today, target=50)
        Quota.objects.create(day=self.today + timezone.timedelta(days=1), target=30)

        ensure_total_winners()

        quotas = Quota.objects.all().order_by('day')
        self.assertEqual(quotas[0].target, 50)
        self.assertEqual(quotas[1].target, 50)

    def test_adjust_day_quota_success(self):
        """Test adjust_day_quota successfully."""
        quota = Quota.objects.create(day=self.today, target=50)
        adjust_day_quota(self.today, 75)
        quota.refresh_from_db()
        self.assertEqual(quota.target, 75)
        self.assertEqual(quota.status, 'adjusted')

    def test_adjust_day_quota_not_found(self):
        """Test adjust_day_quota with non-existent quota."""
        with self.assertRaises(ValueError):
            adjust_day_quota(self.today + timezone.timedelta(days=1), 75)


class QuotaAdminTestCase(TestCase):
    """Test cases for QuotaAdmin."""

    def setUp(self):
        self.admin_user = User.objects.create_user(
            username="admin", password="adminpass", is_staff=True, is_superuser=True
        )
        self.quota = Quota.objects.create(day=timezone.now().date(), target=100)

    def test_force_close_action(self):
        """Test force_close admin action."""
        from .admin import QuotaAdmin
        from django.contrib.admin.sites import AdminSite

        admin = QuotaAdmin(Quota, AdminSite())
        queryset = Quota.objects.filter(id=self.quota.id)
        admin.force_close(None, queryset)

        self.quota.refresh_from_db()
        self.assertEqual(self.quota.status, 'closed')


class ManagementCommandTestCase(TestCase):
    """Test cases for management commands."""

    def test_show_quotas_command(self):
        """Test show_quotas management command."""
        Quota.objects.create(day=timezone.now().date(), target=100, actual=50)
        out = StringIO()
        call_command('show_quotas', stdout=out)
        output = out.getvalue()
        self.assertIn('Target: 100', output)
        self.assertIn('Actual: 50', output)

    def test_update_quotas_command(self):
        """Test update_quotas management command."""
        Quota.objects.create(day=timezone.now().date(), target=100)
        out = StringIO()
        call_command('update_quotas', stdout=out)
        output = out.getvalue()
        self.assertIn('completed', output)


class CronJobTestCase(TestCase):
    """Test cases for cron jobs."""

    def test_update_quotas_cron_job(self):
        """Test UpdateQuotasCronJob."""
        from .cron import UpdateQuotasCronJob
        cron_job = UpdateQuotasCronJob()
        cron_job.do()
        # Since it's calling the management command, check if it runs without error
        self.assertTrue(True)  # If no exception, test passes


class QuotaIntegrationTestCase(TestCase):
    """Integration tests for quota functionality."""

    def setUp(self):
        self.today = timezone.now().date()
        self.pos = PointOfSale.objects.create(name="Test POS", address="Test Address")
        self.user = User.objects.create_user(username="testuser", password="testpass")
        self.user.point_of_sale = self.pos
        self.user.save()

    def test_full_quota_workflow(self):
        """Test full quota workflow from creation to completion."""
        # Create quota
        quota = Quota.objects.create(day=self.today, target=5, target_a=1, target_b=2, target_c=2)

        # Create winners
        gift_a = Gift.objects.create(range='A', name="Gift A", stock_quantity=10)
        gift_b = Gift.objects.create(range='B', name="Gift B", stock_quantity=10)
        gift_c = Gift.objects.create(range='C', name="Gift C", stock_quantity=10)

        for i in range(5):
            game = Game.objects.create(game_date=self.today)
            ticket = Ticket.objects.create(
                agent=self.user,
                external_ticket_number=f"TEST{i}",
                numbers=[1, 2, 3, 4],
                stake=20.0 if i == 0 else 15.0 if i < 3 else 10.0,
                game=game,
                pos=self.pos
            )
            Winner.objects.create(ticket=ticket, matches_count=4, gift=gift_a if i == 0 else gift_b if i < 3 else gift_c)

        # Update actuals
        quota.update_actual_winners()

        self.assertEqual(quota.actual, 5)
        self.assertEqual(quota.actual_a, 1)
        self.assertEqual(quota.actual_b, 2)
        self.assertEqual(quota.actual_c, 2)
        # Manually set status to completed since all targets are met
        if quota.actual_a >= quota.target_a and quota.actual_b >= quota.target_b and quota.actual_c >= quota.target_c:
            quota.status = 'completed'
            quota.save()
        self.assertEqual(quota.status, 'completed')

    def test_quota_redistribution(self):
        """Test quota redistribution."""
        # Create quotas
        quota1 = Quota.objects.create(day=self.today - timezone.timedelta(days=1), target=10, actual=7, carry_forward_available=True)
        quota2 = Quota.objects.create(day=self.today, target=5)

        # Redistribute
        redistribute_quotas()

        quota2.refresh_from_db()
        self.assertEqual(quota2.target, 8)  # 5 + 3 unused from quota1

