
from django.db import models, transaction
from django.contrib.auth.models import AbstractUser



class PointOfSale(models.Model):
    """
    Model representing a point of sale location.
    """
    name = models.CharField(max_length=100)
    address = models.CharField(max_length=255)
    city = models.CharField(max_length=100, null=True, blank=True)
    active = models.BooleanField(default=False)

    def __str__(self):
        return self.name



class DailyPOSAssignment(models.Model):
    """
    Model tracking daily POS assignments per agent.
    This replaces static POS assignments with dynamic daily tracking.
    """
    agent = models.ForeignKey('CustomUser', on_delete=models.CASCADE, related_name='daily_pos_assignments')
    pos = models.ForeignKey(PointOfSale, on_delete=models.CASCADE, related_name='daily_assignments')
    date = models.DateField()
    assigned_by = models.ForeignKey('CustomUser', on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_pos')
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ('agent', 'date')
        ordering = ['-date', 'agent__username']
        verbose_name = 'Daily POS Assignment'
        verbose_name_plural = 'Daily POS Assignments'

    def __str__(self):
        return f"{self.agent.username} -> {self.pos.name} on {self.date}"





    def save(self, *args, **kwargs):
        """
        Override save to update the agent's point_of_sale field only for today's assignments.
        POS activation is now handled by signals.py for better separation of concerns.
        """
        from django.utils import timezone
        
        # Store if this is a new object before saving
        is_new = not self.pk
        
        super().save(*args, **kwargs)
        
        # Only update agent's point_of_sale if this assignment is for today
        if self.is_active and self.date == timezone.now().date():
            self.agent.point_of_sale = self.pos
            self.agent.save(update_fields=['point_of_sale'])
        
        # POS activation is now handled by signals.py
        # This provides better separation of concerns and reliability







    def delete(self, *args, **kwargs):
        """
        Override delete to handle POS activation status.
        POS activation is now handled by signals.py for better separation of concerns.
        """
        # Call parent delete - signals.py will handle POS activation updates
        super().delete(*args, **kwargs)

    @classmethod
    def get_agent_pos_for_date(cls, agent, date):
        """
        Get the POS assignment for a specific agent and date.
        Returns the POS or None if no assignment exists.
        """
        assignment = cls.objects.filter(agent=agent, date=date, is_active=True).first()
        return assignment.pos if assignment else None

    @classmethod
    def get_agents_for_pos(cls, pos, date):
        """
        Get all agents assigned to a specific POS for a given date.
        """
        return cls.objects.filter(pos=pos, date=date, is_active=True).select_related('agent')

    @classmethod
    def sync_agent_pos_field(cls, date):
        """
        Synchronize all agent point_of_sale fields with their daily assignments for a specific date.
        This ensures that all systems see the correct POS assignment.
        """
        assignments = cls.objects.filter(date=date, is_active=True).select_related('agent')
        
        for assignment in assignments:
            if assignment.agent.point_of_sale != assignment.pos:
                assignment.agent.point_of_sale = assignment.pos
                assignment.agent.save(update_fields=['point_of_sale'])


    @classmethod
    def apply_daily_rotation(cls, date, rotation_config=None):
        """
        Apply daily POS rotation based on configuration.
        rotation_config: dict with agent_id -> pos_name mappings
        """
        if not rotation_config:
            return

        with transaction.atomic():
            # Remove existing assignments for this date
            cls.objects.filter(date=date).delete()
            
            successful_assignments = 0
            errors = []
            
            for agent_id, pos_name in rotation_config.items():
                try:
                    agent = CustomUser.objects.get(id=agent_id, role='AGENT')
                    pos = PointOfSale.objects.get(name=pos_name)
                    
                    # Check if POS is active
                    if not pos.active:
                        errors.append(f"POS '{pos_name}' is not active. Cannot assign agent '{agent.username}'.")
                        continue
                    
                    assignment = cls.objects.create(
                        agent=agent,
                        pos=pos,
                        date=date,
                        assigned_by=None  # Will be set by caller
                    )
                    
                    successful_assignments += 1
                    
                except (CustomUser.DoesNotExist, PointOfSale.DoesNotExist) as e:
                    errors.append(f"Error assigning agent {agent_id} to POS {pos_name}: {str(e)}")
                    continue
            
            return successful_assignments, errors


class CustomUser(AbstractUser):
    """
    Custom user model extending Django's AbstractUser.
    Includes role-based hierarchy: Admin manages supervisors, supervisors manage agents.
    """
    class Roles(models.TextChoices):
        ADMIN = "ADMIN", "Admin"
        SUPERVISOR = "SUPERVISOR", "Supervisor"
        AGENT = "AGENT", "Agent"

    role = models.CharField(max_length=20, choices=Roles.choices, default=Roles.ADMIN)
    phone_number = models.CharField(max_length=15, unique=True, null=True, blank=True)
    plain_password = models.CharField(max_length=128, null=True, blank=True)  # Store plain text password for display
    point_of_sale = models.ForeignKey(PointOfSale, on_delete=models.CASCADE, null=True, blank=True, related_name='agents')  # Legacy field - use DailyPOSAssignment for daily tracking
    supervisor = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='agents')  # For agents, links to their supervisor

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"

    def get_current_pos(self, date=None):
        """
        Get the current POS assignment for this agent for a specific date.
        Falls back to legacy point_of_sale if no daily assignment exists.
        """
        if date is None:
            from django.utils import timezone
            date = timezone.now().date()
        
        # Try to get daily assignment first
        daily_pos = DailyPOSAssignment.get_agent_pos_for_date(self, date)
        if daily_pos:
            return daily_pos
        
        # Fall back to legacy field if no daily assignment
        return self.point_of_sale
