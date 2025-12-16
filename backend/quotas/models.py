from django.db import models
from django.core.exceptions import ValidationError
from django.utils import timezone
from cores.models import BaseModel
from users.models import PointOfSale
import math
from cores.constants import RANGE_PERCENTAGES
from users.models import PointOfSale


class PosLimit(BaseModel):
    """
    Model for configurable POS-level winner limits per day.
    If not set, system uses proportional distribution.
    """
    day = models.DateField()
    pos = models.ForeignKey(PointOfSale, on_delete=models.CASCADE)
    max_winners_a = models.PositiveIntegerField(default=0, help_text="Maximum A-range winners for this POS")
    max_winners_b = models.PositiveIntegerField(default=0, help_text="Maximum B-range winners for this POS")
    max_winners_c = models.PositiveIntegerField(default=0, help_text="Maximum C-range winners for this POS")
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ('day', 'pos')
        ordering = ['day', 'pos__name']

    def __str__(self):
        return f"{self.pos.name} - {self.day}: A:{self.max_winners_a} B:{self.max_winners_b} C:{self.max_winners_c}"


class Quota(BaseModel):
    """
    Model representing daily quota for winners.
    """
    day = models.DateField()  
    target = models.IntegerField(default=0, null=True)  
    target_a = models.IntegerField(default=0, null=True)  
    target_b = models.IntegerField(default=0, null=True)  
    target_c = models.IntegerField(default=0, null=True)  
    actual = models.PositiveIntegerField(default=0, null=True)  
    actual_a = models.PositiveIntegerField(default=0, null=True)  
    actual_b = models.PositiveIntegerField(default=0, null=True)  
    actual_c = models.PositiveIntegerField(default=0, null=True)  
    status = models.CharField(
        max_length=20,
        choices=[
            ('active', 'Active'),
            ('completed', 'Completed'),
            ('adjusted', 'Adjusted'),
            ('closed', 'Closed')
        ],
        default='active'
    )
    carry_forward = models.PositiveIntegerField(default=0)  # Unused quotas carried to future days
    carry_forward_available = models.BooleanField(default=False)  # Has unused quotas to distribute
    win_probability = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=50.00,
        help_text="Percentage chance (0-100) of allowing a win, overriding strict quota limits"
    )

    class Meta:
        ordering = ['day']
        unique_together = ('day',)  # Ensure unique per day


    def clean(self):
        # No specific validation for date range - can be any valid date
        pass

    def save(self, *args, **kwargs):
        self.full_clean()
        is_new = not self.pk  # Check if this is a new instance
        super().save(*args, **kwargs)
        
        # Automatically create/update POS limits when quota is saved
        # Import here to avoid circular imports
        from .services.quota_pos_limits import create_or_update_pos_limits_for_quota
        create_or_update_pos_limits_for_quota(self)

    @property
    def is_active(self):
        """Check if this is the current active day."""
        return self.status == 'active'

    @property
    def is_completed(self):
        """Check if quota is met or exceeded."""
        return self.actual >= self.target

    @property
    def unused_quotas(self):
        """Calculate unused quotas."""
        return max(0, self.target - self.actual)

    def update_actual_winners(self):
        """
        Update actual winners for this quota based on winners from the day.
        """
        from games.models import Winner
        winners = Winner.objects.filter(ticket__game__game_date=self.day)
        self.actual = winners.count()
        self.actual_a = winners.filter(gift__range='A').count()
        self.actual_b = winners.filter(gift__range='B').count()
        self.actual_c = winners.filter(gift__range='C').count()
        self.save()

    @staticmethod
    def close_past_days():
        """
        Close quotas for past days.
        """
        today = timezone.now().date()
        Quota.objects.filter(day__lt=today, status='active').update(status='closed')

    @staticmethod
    def update_statuses():
        """
        Update statuses of quotas.
        """
        today = timezone.now().date()
        Quota.objects.filter(day__lt=today, status='active').update(status='closed')

    @staticmethod
    def redistribute_unused_quotas():
        """
        Redistribute unused quotas to future days.
        """
        today = timezone.now().date()
        unfinished_quotas = Quota.objects.filter(day__lt=today, status='active', carry_forward_available=True)

        for quota in unfinished_quotas:
            unused = quota.unused_quotas
            if unused > 0:
                # Find next day quota
                next_day = quota.day + timezone.timedelta(days=1)
                next_quota = Quota.objects.filter(day=next_day).first()
                if next_quota:
                    next_quota.target += unused
                    next_quota.save()

    def __str__(self):
        return f"{self.day}: Target {self.target}, Actual {self.actual}, Status {self.status}"
