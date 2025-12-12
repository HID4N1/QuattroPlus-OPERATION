from django.test import TestCase
from django.utils import timezone
from django.contrib.auth import get_user_model
from users.models import PointOfSale, DailyPOSAssignment

User = get_user_model()


class DailyPOSAssignmentTestCase(TestCase):
    """
    Test cases for DailyPOSAssignment functionality.
    """
    
    def setUp(self):
        """Set up test data."""
        # Create test users
        self.admin_user = User.objects.create_user(
            username='admin', 
            password='testpass', 
            role='ADMIN'
        )
        
        self.supervisor = User.objects.create_user(
            username='supervisor', 
            password='testpass', 
            role='SUPERVISOR'
        )
        
        self.agent1 = User.objects.create_user(
            username='agent1', 
            password='testpass', 
            role='AGENT',
            supervisor=self.supervisor
        )
        
        self.agent2 = User.objects.create_user(
            username='agent2', 
            password='testpass', 
            role='AGENT',
            supervisor=self.supervisor
        )
        

        # Create test POS (start as inactive to test activation)
        self.pos1 = PointOfSale.objects.create(
            name='POS 1',
            address='123 Main St',
            city='Test City',
            active=False
        )
        
        self.pos2 = PointOfSale.objects.create(
            name='POS 2',
            address='456 Oak St',
            city='Test City',
            active=False
        )
        
        self.test_date = timezone.now().date()

    def test_daily_assignment_syncs_agent_pos_field(self):
        """Test that creating a daily assignment updates the agent's point_of_sale field."""
        # Initially agent should have no POS
        self.assertIsNone(self.agent1.point_of_sale)
        
        # Create daily assignment
        assignment = DailyPOSAssignment.objects.create(
            agent=self.agent1,
            pos=self.pos1,
            date=self.test_date,
            assigned_by=self.admin_user
        )
        
        # Refresh agent from database
        self.agent1.refresh_from_db()
        
        # Agent's point_of_sale should now be updated
        self.assertEqual(self.agent1.point_of_sale, self.pos1)

    def test_get_agent_pos_for_date(self):
        """Test the get_agent_pos_for_date method."""
        # No assignment yet
        pos = DailyPOSAssignment.get_agent_pos_for_date(self.agent1, self.test_date)
        self.assertIsNone(pos)
        
        # Create assignment
        DailyPOSAssignment.objects.create(
            agent=self.agent1,
            pos=self.pos1,
            date=self.test_date,
            assigned_by=self.admin_user
        )
        
        # Should return the POS
        pos = DailyPOSAssignment.get_agent_pos_for_date(self.agent1, self.test_date)
        self.assertEqual(pos, self.pos1)


    def test_get_agents_for_pos(self):
        """Test the get_agents_for_pos method."""
        # Create assignments for different agents
        DailyPOSAssignment.objects.create(
            agent=self.agent1,
            pos=self.pos1,
            date=self.test_date,
            assigned_by=self.admin_user
        )
        
        DailyPOSAssignment.objects.create(
            agent=self.agent2,
            pos=self.pos1,
            date=self.test_date,
            assigned_by=self.admin_user
        )
        
        # Get agents for pos1 (returns DailyPOSAssignment objects with agent relation)
        assignments = DailyPOSAssignment.get_agents_for_pos(self.pos1, self.test_date)
        agent_usernames = [assignment.agent.username for assignment in assignments]
        
        # Should have both agents
        self.assertEqual(len(assignments), 2)
        self.assertIn('agent1', agent_usernames)
        self.assertIn('agent2', agent_usernames)

    def test_unique_constraint_per_agent_per_date(self):
        """Test that one agent can't have two assignments on the same date."""
        # Create first assignment
        DailyPOSAssignment.objects.create(
            agent=self.agent1,
            pos=self.pos1,
            date=self.test_date,
            assigned_by=self.admin_user
        )
        
        # Try to create second assignment for same agent and date
        with self.assertRaises(Exception):  # IntegrityError
            DailyPOSAssignment.objects.create(
                agent=self.agent1,
                pos=self.pos2,
                date=self.test_date,
                assigned_by=self.admin_user
            )

    def test_sync_agent_pos_field_method(self):
        """Test the sync_agent_pos_field method."""
        # Create assignments
        DailyPOSAssignment.objects.create(
            agent=self.agent1,
            pos=self.pos1,
            date=self.test_date,
            assigned_by=self.admin_user
        )
        
        DailyPOSAssignment.objects.create(
            agent=self.agent2,
            pos=self.pos2,
            date=self.test_date,
            assigned_by=self.admin_user
        )
        
        # Manually change agent POS to test sync
        self.agent1.point_of_sale = self.pos2
        self.agent2.point_of_sale = self.pos1
        self.agent1.save()
        self.agent2.save()
        
        # Sync should update POS fields
        DailyPOSAssignment.sync_agent_pos_field(self.test_date)
        
        # Refresh from database
        self.agent1.refresh_from_db()
        self.agent2.refresh_from_db()
        
        # POS fields should be updated
        self.assertEqual(self.agent1.point_of_sale, self.pos1)
        self.assertEqual(self.agent2.point_of_sale, self.pos2)


    def test_apply_daily_rotation(self):
        """Test the apply_daily_rotation method."""
        # Make POS active first (required by the method)
        self.pos1.active = True
        self.pos1.save()
        self.pos2.active = True
        self.pos2.save()
        
        rotation_config = {
            self.agent1.id: 'POS 1',
            self.agent2.id: 'POS 2'
        }
        
        # Apply rotation
        successful_assignments, errors = DailyPOSAssignment.apply_daily_rotation(self.test_date, rotation_config)
        
        # Check that assignments were created
        self.assertEqual(successful_assignments, 2)
        self.assertEqual(len(errors), 0)
        
        assignments = DailyPOSAssignment.objects.filter(date=self.test_date)
        self.assertEqual(assignments.count(), 2)
        
        # Check agent POS fields were updated
        self.agent1.refresh_from_db()
        self.agent2.refresh_from_db()
        
        self.assertEqual(self.agent1.point_of_sale, self.pos1)
        self.assertEqual(self.agent2.point_of_sale, self.pos2)

    def test_get_current_pos_method_on_user(self):
        """Test the get_current_pos method on CustomUser."""
        # No assignment initially
        pos = self.agent1.get_current_pos(self.test_date)
        self.assertIsNone(pos)
        
        # Create assignment
        DailyPOSAssignment.objects.create(
            agent=self.agent1,
            pos=self.pos1,
            date=self.test_date,
            assigned_by=self.admin_user
        )
        
        # Should return the assigned POS
        pos = self.agent1.get_current_pos(self.test_date)
        self.assertEqual(pos, self.pos1)
        
        # Test fallback to legacy field
        self.agent1.point_of_sale = self.pos2
        self.agent1.save()
        
        # Clear daily assignment
        DailyPOSAssignment.objects.filter(agent=self.agent1, date=self.test_date).delete()
        

        # Should fallback to legacy field
        pos = self.agent1.get_current_pos(self.test_date)
        self.assertEqual(pos, self.pos2)


    def test_pos_activation_based_on_assignments(self):
        """Test that POS becomes active when assigned agents and inactive when no assignments."""
        # Initially POS should be inactive
        self.pos1.refresh_from_db()
        self.assertFalse(self.pos1.active)
        
        # Assign an agent to the POS for today
        assignment = DailyPOSAssignment.objects.create(
            agent=self.agent1,
            pos=self.pos1,
            date=self.test_date,
            assigned_by=self.admin_user
        )
        
        # POS should now be active
        self.pos1.refresh_from_db()
        self.assertTrue(self.pos1.active)
        
        # Remove the assignment
        assignment.delete()
        
        # POS should be inactive again
        self.pos1.refresh_from_db()
        self.assertFalse(self.pos1.active)

