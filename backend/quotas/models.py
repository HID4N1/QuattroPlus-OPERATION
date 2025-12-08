from django.db import models
from django.core.exceptions import ValidationError
from django.utils import timezone
from cores.models import BaseModel
from users.models import PointOfSale
import math
from cores.constants import RANGE_PERCENTAGES

class DailyActivePOS(BaseModel):
    """
    Tracks active POS for each day, assigned manually.
    """
    day = models.DateField()
    pos = models.ForeignKey(PointOfSale, on_delete=models.CASCADE)

    class Meta:
        unique_together = ('day', 'pos')
        ordering = ['day', 'pos']

    def __str__(self):
        return f"{self.day} - {self.pos.name}"

class Quota(BaseModel):
    """
    Model representing daily quota for winners.
    """
    day = models.DateField()  # Specific date for the quota
    target = models.IntegerField(default=0, null=True)  # Total target winners
    target_a = models.IntegerField(default=0, null=True)  # Target for range A (50+)
    target_b = models.IntegerField(default=0, null=True)  # Target for range B (10-50)
    target_c = models.IntegerField(default=0, null=True)  # Target for range C (5-10)
    actual = models.PositiveIntegerField(default=0, null=True)  # Total actual winners
    actual_a = models.PositiveIntegerField(default=0, null=True)  # Actual winners in range A
    actual_b = models.PositiveIntegerField(default=0, null=True)  # Actual winners in range B
    actual_c = models.PositiveIntegerField(default=0, null=True)  # Actual winners in range C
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

    class Meta:
        ordering = ['day']
        unique_together = ('day',)  # Ensure unique per day

    def clean(self):
        # No specific validation for date range - can be any valid date
        pass

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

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

    def __str__(self):
        return f"{self.day}: Target {self.target}, Actual {self.actual}, Status {self.status}"
