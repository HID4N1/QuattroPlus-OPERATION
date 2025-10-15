from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework import status
from .models import Quota
from .utils import redistribute_quotas, get_current_status, get_campaign_projection
from cores.constants import TOTAL_CAMPAIGN_WINNERS, INITIAL_QUOTA_TARGETS

User = get_user_model()

class QuotaModelTest(TestCase):
    def setUp(self):
        Quota.initialize_quotas()

    def test_initialize_quotas(self):
        quotas = Quota.objects.all().order_by('day')
        self.assertEqual(quotas.count(), 12)
        total_targets = sum(q.target_winners for q in quotas)
        self.assertEqual(total_targets, TOTAL_CAMPAIGN_WINNERS)

    def test_redistribute_quotas(self):
        # Simulate underperformance on day 1
        day1 = Quota.objects.get(day=1)
        day1.actual_winners = day1.target_winners - 50
        day1.save()

        redistribute_quotas()

        total_targets = sum(q.target_winners for q in Quota.objects.all())
        self.assertEqual(total_targets, TOTAL_CAMPAIGN_WINNERS)

        # Check that total is maintained
        total_targets = sum(q.target_winners for q in Quota.objects.all())
        self.assertEqual(total_targets, TOTAL_CAMPAIGN_WINNERS)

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
