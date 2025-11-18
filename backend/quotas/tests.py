from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework import status
from .models import Quota, DailyActivePOS
from .utils import redistribute_quotas, get_current_status, get_campaign_projection, calculate_gift_ratios, manual_redistribute, adjust_day_quota, ensure_total_winners
from cores.constants import TOTAL_CAMPAIGN_WINNERS, INITIAL_QUOTA_TARGETS, GIFT_RANGES, DEV_CAMPAIGN_START_DATE, CAMPAIGN_START_DATE, POS_TRAFFIC_MULTIPLIERS
from games.models import Winner, Ticket, Game
from users.models import PointOfSale
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.db import IntegrityError
import datetime

User = get_user_model()

class QuotaModelTest(TestCase):
    def setUp(self):
        Quota.initialize_quotas()

    def test_initialize_quotas(self):
        quotas = Quota.objects.all().order_by('day')
        self.assertEqual(quotas.count(), 14)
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

    def test_initialize_dev_quotas(self):
        # Clear existing quotas
        Quota.objects.all().delete()
        # Initialize dev quotas
        Quota.initialize_quotas(is_production=False)
        quotas = Quota.objects.all().order_by('day')
        self.assertEqual(quotas.count(), 4)  # Dev has 4 days
        total_targets = sum(q.target_winners for q in quotas)
        self.assertEqual(total_targets, 100)  # DEV_TOTAL_CAMPAIGN_WINNERS
        # Check day 1 targets and ranges
        day1 = quotas.get(day=1)
        self.assertEqual(day1.target_winners, 25)
        self.assertEqual(day1.target_a, 2)  # 25 * 0.10
        self.assertEqual(day1.target_b, 7)  # 25 * 0.30
        self.assertEqual(day1.target_c, 16)  # 25 - 2 - 7

    def test_redistribute_dev_quotas(self):
        # Clear existing quotas
        Quota.objects.all().delete()
        # Initialize dev quotas
        Quota.initialize_quotas(is_production=False)
        # Simulate underperformance on day 1
        day1 = Quota.objects.get(day=1)
        day1.actual_winners = 20  # Unused = 5
        day1.save()
        # Call redistribute
        Quota.redistribute_unused_quotas()
        # Check total targets remain 100
        total_targets = sum(q.target_winners for q in Quota.objects.all())
        self.assertEqual(total_targets, 100)
        # Check ranges sum to target_winners for each quota
        for q in Quota.objects.all():
            self.assertEqual(q.target_a + q.target_b + q.target_c, q.target_winners)

    def test_initialize_production_quotas(self):
        # Clear existing quotas
        Quota.objects.all().delete()
        # Initialize production quotas
        Quota.initialize_quotas(is_production=True)
        quotas = Quota.objects.all().order_by('day')
        self.assertEqual(quotas.count(), 14)  # Production has 14 days
        total_targets = sum(q.target_winners for q in quotas)
        self.assertEqual(total_targets, 5000)  # TOTAL_CAMPAIGN_WINNERS
        # Check day 1 targets and ranges
        day1 = quotas.get(day=1)
        self.assertEqual(day1.target_winners, 709)
        self.assertEqual(day1.target_a, int(709 * 0.10))  # 70
        self.assertEqual(day1.target_b, int(709 * 0.30))  # 212
        self.assertEqual(day1.target_c, 709 - 70 - 212)  # 427

    def test_dynamic_quota_creation_in_games(self):
        from users.models import PointOfSale
        from games.models import Game, Ticket
        from django.contrib.auth import get_user_model
        from django.utils import timezone

        # Clear quotas
        Quota.objects.all().delete()
        # Create POS and user
        pos = PointOfSale.objects.create(name='DynamicPOS', address='Addr', city='City')
        User = get_user_model()
        user = User.objects.create_user(username='dynamic_agent', password='pass', role='AGENT', phone_number='1234567893', point_of_sale=pos)
        # Create game and ticket (this should trigger dynamic quota creation)
        game = Game.objects.create(game_date=timezone.now().date())
        ticket = Ticket.objects.create(agent=user, external_ticket_number='dynamic123', numbers=[1,2,3,4], stake=10.0, game=game, pos=pos)
        # Check quota was created
        quotas = Quota.objects.all()
        self.assertEqual(quotas.count(), 1)
        quota = quotas.first()
        self.assertEqual(quota.day, 1)  # Assuming today is day 1
        self.assertEqual(quota.pos, pos)
        self.assertEqual(quota.target_winners, 25)  # Dev default
        self.assertEqual(quota.target_a, 2)
        self.assertEqual(quota.target_b, 7)
        self.assertEqual(quota.target_c, 16)

    def test_redistribute_with_pos_quotas(self):
        from users.models import PointOfSale
        # Clear quotas
        Quota.objects.all().delete()
        # Create POS
        pos = PointOfSale.objects.create(name='RedistPOS', address='Addr', city='City')
        # Initialize dev quotas for POS
        Quota.initialize_quotas(is_production=False)
        # Create per-POS quota for day 1
        quota_pos = Quota.objects.create(day=1, pos=pos, target_winners=25, target_a=2, target_b=7, target_c=16, is_production=False)
        # Simulate underperformance
        quota_pos.actual_winners = 20
        quota_pos.save()
        # Call redistribute
        Quota.redistribute_unused_quotas()
        # Check total for this POS group
        pos_quotas = Quota.objects.filter(pos=pos)
        total_targets = sum(q.target_winners for q in pos_quotas)
        self.assertEqual(total_targets, 100)  # Should cap at dev total
        # Check ranges
        for q in pos_quotas:
            self.assertEqual(q.target_a + q.target_b + q.target_c, q.target_winners)

    def test_actual_a_b_c_properties(self):
        # Clear quotas
        Quota.objects.all().delete()
        # Create POS and quota
        pos = PointOfSale.objects.create(name='TestPOS', address='Addr', city='City')
        quota = Quota.objects.create(day=1, pos=pos, target_winners=10, target_a=1, target_b=3, target_c=6, is_production=False)
        # Create user
        user = User.objects.create_user(username='testuser', password='pass', role='AGENT', phone_number='1234567890')
        # Create games and winners for day 1 (dev start date)
        game_date = DEV_CAMPAIGN_START_DATE
        game = Game.objects.create(game_date=game_date)
        # A: stake >=50
        ticket_a = Ticket.objects.create(agent=user, external_ticket_number='a1', numbers=[1,2,3,4], stake=60.0, game=game, pos=pos)
        Winner.objects.create(ticket=ticket_a, matches_count=2)
        # B: 10-50
        ticket_b = Ticket.objects.create(agent=user, external_ticket_number='b1', numbers=[1,2,3,4], stake=30.0, game=game, pos=pos)
        Winner.objects.create(ticket=ticket_b, matches_count=2)
        # C: 5-10
        ticket_c = Ticket.objects.create(agent=user, external_ticket_number='c1', numbers=[1,2,3,4], stake=7.0, game=game, pos=pos)
        Winner.objects.create(ticket=ticket_c, matches_count=2)
        # Check properties
        self.assertEqual(quota.actual_a, 1)
        self.assertEqual(quota.actual_b, 1)
        self.assertEqual(quota.actual_c, 1)

    def test_quota_validation_invalid_day(self):
        quota = Quota(day=15, target_winners=10)
        with self.assertRaises(ValidationError):
            quota.save()

    def test_quota_unique_together(self):
        pos = PointOfSale.objects.create(name='UniquePOS', address='Addr', city='City')
        Quota.objects.create(day=1, pos=pos, target_winners=10)
        with self.assertRaises(IntegrityError):
            Quota.objects.create(day=1, pos=pos, target_winners=20)

    def test_redistribute_edge_cases(self):
        # Test no future days (all days closed)
        Quota.objects.all().delete()
        Quota.initialize_quotas(is_production=False)
        for q in Quota.objects.filter(day__gt=1):
            q.status = 'closed'
            q.save()
        day1 = Quota.objects.get(day=1)
        day1.actual_winners = 20  # Unused 5
        day1.save()
        Quota.redistribute_unused_quotas()  # Should not crash, no redistribution
        # Targets unchanged
        for q in Quota.objects.all():
            self.assertEqual(q.target_winners, 25 if q.day == 1 else 25)  # Dev targets

    def test_redistribute_large_unused(self):
        Quota.objects.all().delete()
        Quota.initialize_quotas(is_production=False)
        day1 = Quota.objects.get(day=1)
        day1.actual_winners = 0  # Unused 25
        day1.save()
        Quota.redistribute_unused_quotas()
        total_targets = sum(q.target_winners for q in Quota.objects.all())
        self.assertEqual(total_targets, 100)  # Capped

    def test_redistribute_with_traffic_multipliers(self):
        # Assuming POS_TRAFFIC_MULTIPLIERS has data
        Quota.objects.all().delete()
        pos = PointOfSale.objects.create(name='TrafficPOS', address='Addr', city='City')
        # Mock multiplier for pos.id day 2: 2.0
        if pos.id not in POS_TRAFFIC_MULTIPLIERS:
            POS_TRAFFIC_MULTIPLIERS[pos.id] = {2: 2.0}
        DailyActivePOS.objects.create(day=1, pos=pos)
        DailyActivePOS.objects.create(day=2, pos=pos)
        Quota.initialize_quotas(is_production=False)
        day1 = Quota.objects.get(day=1, pos=pos)
        day1.actual_winners = 20
        day1.save()
        Quota.redistribute_unused_quotas()
        day2 = Quota.objects.get(day=2, pos=pos)
        # Day 2 should have higher target due to multiplier
        self.assertGreater(day2.target_winners, 25)  # Base 25, but adjusted

    def test_quota_adjustment_and_carry_forward(self):
        day1 = Quota.objects.get(day=1)
        original_target = day1.target_winners
        # Adjust target up
        adjust_day_quota(1, original_target + 50)
        day1.refresh_from_db()
        self.assertEqual(day1.target_winners, original_target + 50)
        self.assertTrue(day1.is_adjusted)
        # Simulate underperformance
        day1.actual_winners = day1.target_winners - 20
        day1.save()
        # Redistribute, should carry forward or adjust future
        Quota.redistribute_unused_quotas()
        day1.refresh_from_db()
        self.assertTrue(day1.carry_forward_available)  # Assuming logic sets this

    def test_quota_hit_status_change(self):
        day1 = Quota.objects.get(day=1)
        day1.actual_winners = day1.target_winners
        day1.save()
        self.assertTrue(day1.is_completed)
        self.assertEqual(day1.status, 'active')  # Status might not auto-change, but property works

    def test_day_end_status_closed(self):
        day1 = Quota.objects.get(day=1)
        day1.status = 'closed'
        day1.save()
        self.assertEqual(day1.status, 'closed')
        # Test that closed quotas don't get redistributed
        Quota.redistribute_unused_quotas()  # Should skip closed days

    def test_update_actual_winners_multiple_games(self):
        # Create multiple games on day 1
        game1 = Game.objects.create(game_date=DEV_CAMPAIGN_START_DATE)
        game2 = Game.objects.create(game_date=DEV_CAMPAIGN_START_DATE + timezone.timedelta(days=1))  # Day 2, but for day1 quota
        user = User.objects.create_user(username='multiuser', password='pass', role='AGENT', phone_number='1234567895')
        # Winners on game1 (day1)
        ticket1 = Ticket.objects.create(agent=user, external_ticket_number='multi1', numbers=[1,2,3,4], stake=60.0, game=game1)
        Winner.objects.create(ticket=ticket1, matches_count=2)
        ticket2 = Ticket.objects.create(agent=user, external_ticket_number='multi2', numbers=[1,2,3,4], stake=30.0, game=game1)
        Winner.objects.create(ticket=ticket2, matches_count=2)
        # Winners on game2 (day2)
        ticket3 = Ticket.objects.create(agent=user, external_ticket_number='multi3', numbers=[1,2,3,4], stake=10.0, game=game2)
        Winner.objects.create(ticket=ticket3, matches_count=2)
        day1 = Quota.objects.get(day=1)
        day1.update_actual_winners()
        self.assertEqual(day1.actual_winners, 2)  # Only from day1 games

    def test_manual_redistribute_with_carry_forward(self):
        day1 = Quota.objects.get(day=1)
        day2 = Quota.objects.get(day=2)
        unused = 30
        day1.actual_winners = day1.target_winners - unused
        day1.save()
        manual_redistribute(1, [2], [unused])
        day2.refresh_from_db()
        self.assertEqual(day2.target_winners, INITIAL_QUOTA_TARGETS[2] + unused)
        day1.refresh_from_db()
        self.assertEqual(day1.carry_forward, unused)  # Assuming manual_redistribute sets carry_forward

    def test_adjust_day_quota_edge_cases(self):
        day1 = Quota.objects.get(day=1)
        # Adjust to zero
        adjust_day_quota(1, 0)
        day1.refresh_from_db()
        self.assertEqual(day1.target_winners, 0)
        # Adjust negative (though model allows)
        adjust_day_quota(1, -10)
        day1.refresh_from_db()
        self.assertEqual(day1.target_winners, -10)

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
        self.assertEqual(len(status_data), 14)
        self.assertIn('day', status_data[0])
        self.assertIn('target', status_data[0])
        self.assertIn('actual', status_data[0])

    def test_get_campaign_projection(self):
        projection = get_campaign_projection()
        self.assertEqual(len(projection), 14)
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
        self.assertEqual(len(response.data), 14)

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
        self.assertEqual(len(response.data), 14)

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

    def test_distribution_endpoint(self):
        from users.models import PointOfSale
        from games.models import Game, Ticket, Winner
        from django.utils import timezone
        from .models import DailyActivePOS, Quota
        # Create 12 POS
        poss = []
        for i in range(1, 13):
            pos = PointOfSale.objects.create(name=f'POS{i}', address=f'Addr{i}', city=f'City{i}')
            poss.append(pos)
        # Set all 12 as active POS for day 1
        for pos in poss:
            DailyActivePOS.objects.create(day=1, pos=pos)
        # Initialize quotas using real logic (distributes initial targets)
        Quota.initialize_quotas()
        # Now create winners matching the target_a, target_b, target_c for each POS to simulate real data
        games = []
        tickets = []
        winners = []
        ticket_counter = 0
        for pos in poss:
            quota = Quota.objects.get(day=1, pos=pos)
            # Create target_a winners in range A (stake >=50)
            for j in range(quota.target_a):
                game = Game.objects.create(game_date=timezone.now().date().replace(day=1))
                ticket = Ticket.objects.create(agent=self.agent_user, external_ticket_number=f'test{ticket_counter}', numbers=[1,2,3,4], stake=60.0, game=game, pos=pos)
                Winner.objects.create(ticket=ticket, matches_count=2)
                ticket_counter += 1
            # Create target_b winners in range B (10-50)
            for j in range(quota.target_b):
                game = Game.objects.create(game_date=timezone.now().date().replace(day=1))
                ticket = Ticket.objects.create(agent=self.agent_user, external_ticket_number=f'test{ticket_counter}', numbers=[1,2,3,4], stake=30.0, game=game, pos=pos)
                Winner.objects.create(ticket=ticket, matches_count=2)
                ticket_counter += 1
            # Create target_c winners in range C (5-10)
            for j in range(quota.target_c):
                game = Game.objects.create(game_date=timezone.now().date().replace(day=1))
                ticket = Ticket.objects.create(agent=self.agent_user, external_ticket_number=f'test{ticket_counter}', numbers=[1,2,3,4], stake=7.0, game=game, pos=pos)
                Winner.objects.create(ticket=ticket, matches_count=2)
                ticket_counter += 1
        # Authenticate and call endpoint
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.get('/api/quotas/day/1/distribution/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.data
        print("Winner Distribution for Day 1 (using initial quota targets):")
        for item in data[:-1]:  # Exclude totals
            print(f"POS {item['pos_name']} (ID: {item['pos_id']}): A={item['a']}, B={item['b']}, C={item['c']}")
        totals = data[-1]
        print(f"Totals: A={totals['total_a']}, B={totals['total_b']}, C={totals['total_c']}, Total Winners={totals['total_winners']}")
        self.assertEqual(len(data), 13)  # 12 POS + 1 totals
        # Check each POS distribution matches targets
        for pos in poss:
            quota = Quota.objects.get(day=1, pos=pos)
            pos_data = next(d for d in data[:-1] if d['pos_id'] == pos.id)
            self.assertEqual(pos_data['a'], quota.target_a)
            self.assertEqual(pos_data['b'], quota.target_b)
            self.assertEqual(pos_data['c'], quota.target_c)
        # Check totals match sum of targets for the active POS only
        total_a = sum(q.target_a for q in Quota.objects.filter(day=1, pos__in=poss))
        total_b = sum(q.target_b for q in Quota.objects.filter(day=1, pos__in=poss))
        total_c = sum(q.target_c for q in Quota.objects.filter(day=1, pos__in=poss))
        total_winners = total_a + total_b + total_c
        self.assertEqual(totals['total_a'], total_a)
        self.assertEqual(totals['total_b'], total_b)
        self.assertEqual(totals['total_c'], total_c)
        self.assertEqual(totals['total_winners'], total_winners)

    def test_distribution_no_winners(self):
        # Test distribution with no winners
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.get('/api/quotas/day/1/distribution/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.data
        # Should have totals with 0
        totals = data[-1]
        self.assertEqual(totals['total_winners'], 0)

    def test_adjust_day_negative_target(self):
        self.client.force_authenticate(user=self.admin_user)
        data = {'target_winners': -10}
        response = self.client.patch('/api/quotas/day/1/adjust/', data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_current_status_with_pos_quotas(self):
        # Create POS quota
        pos = PointOfSale.objects.create(name='StatusPOS', address='Addr', city='City')
        Quota.objects.create(day=1, pos=pos, target_winners=10, is_production=False)
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.get('/api/quotas/current-status/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Should include global and POS quotas

    def test_campaign_projection_with_pos(self):
        pos = PointOfSale.objects.create(name='ProjPOS', address='Addr', city='City')
        Quota.objects.create(day=1, pos=pos, target_winners=10, is_production=False)
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.get('/api/quotas/campaign-projection/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_adjust_day_zero_target(self):
        self.client.force_authenticate(user=self.admin_user)
        data = {'target_winners': 0}
        response = self.client.patch('/api/quotas/day/1/adjust/', data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)  # Assuming validation prevents zero

    def test_redistribute_agent_denied(self):
        # Additional permission check
        self.client.force_authenticate(user=self.agent_user)
        response = self.client.post('/api/quotas/redistribute/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_adjust_day_api_with_carry_forward(self):
        self.client.force_authenticate(user=self.admin_user)
        # Adjust day 1 target down
        original_target = Quota.objects.get(day=1).target_winners
        new_target = original_target - 50
        data = {'target_winners': new_target}
        response = self.client.patch('/api/quotas/day/1/adjust/', data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        day1 = Quota.objects.get(day=1)
        self.assertEqual(day1.target_winners, new_target)
        self.assertTrue(day1.is_adjusted)
        # Simulate underperformance to trigger carry_forward
        day1.actual_winners = new_target - 20
        day1.save()
        # Redistribute
        response = self.client.post('/api/quotas/redistribute/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        day1.refresh_from_db()
        self.assertTrue(day1.carry_forward_available)

    def test_quota_status_api_after_hit(self):
        self.client.force_authenticate(user=self.admin_user)
        day1 = Quota.objects.get(day=1)
        day1.actual_winners = day1.target_winners
        day1.save()
        response = self.client.get('/api/quotas/current-status/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        day1_status = next(item for item in response.data if item['day'] == 1)
        self.assertTrue(day1_status['is_completed'])

    def test_projection_after_adjustment(self):
        self.client.force_authenticate(user=self.admin_user)
        # Adjust day 1
        data = {'target_winners': 800}
        response = self.client.patch('/api/quotas/day/1/adjust/', data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Get projection
        response = self.client.get('/api/quotas/campaign-projection/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        day1_projection = next(item for item in response.data if item['day'] == 1)
        self.assertEqual(day1_projection['target'], 800)
        self.assertTrue(day1_projection['is_adjusted'])
