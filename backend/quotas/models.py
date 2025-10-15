from django.db import models
from django.core.exceptions import ValidationError
from cores.models import BaseModel
from cores.constants import INITIAL_QUOTA_TARGETS, TOTAL_CAMPAIGN_WINNERS, GIFT_RANGES
from games.models import Winner
import math

class Quota(BaseModel):
    """
    Model representing daily quota for winners.
    """
    day = models.PositiveIntegerField(unique=True)  # Day 1 to 12
    target_winners = models.IntegerField(default=0)  # Allow negative temporarily during adjustment
    actual_winners = models.PositiveIntegerField(default=0)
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
    is_adjusted = models.BooleanField(default=False)  # Manually modified
    carry_forward_available = models.BooleanField(default=False)  # Has unused quotas to distribute

    class Meta:
        ordering = ['day']

    def clean(self):
        if not (1 <= self.day <= 12):
            raise ValidationError("Day must be between 1 and 12.")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    @property
    def is_active(self):
        """Check if this is the current active day."""
        # Assuming current day is based on today's date or a campaign start date
        # For simplicity, assume day 1 is active initially
        return self.status == 'active'

    @property
    def is_completed(self):
        """Check if quota is met or exceeded."""
        return self.actual_winners >= self.target_winners

    @property
    def unused_quotas(self):
        """Calculate unused quotas."""
        return max(0, self.target_winners - self.actual_winners)

    def update_actual_winners(self):
        """Update actual winners from Winner model for this day."""
        # Assuming Game has game_date, and Winner is linked to Ticket -> Game
        from games.models import Game
        try:
            game = Game.objects.get(game_date__day=self.day)  # Assuming campaign starts on day 1
            self.actual_winners = Winner.objects.filter(ticket__game=game).count()
            self.save()
        except Game.DoesNotExist:
            pass

    @staticmethod
    def redistribute_unused_quotas():
        """
        Redistribute unused quotas from past days to future days.
        Maintain decreasing trend, total 5,500, and gift ratios.
        """
        quotas = Quota.objects.all().order_by('day')
        total_unused = sum(q.unused_quotas for q in quotas if q.day < 12)  # Up to day 11

        if total_unused == 0:
            return

        future_days = [q for q in quotas if q.day > 1 and q.status != 'closed']
        if not future_days:
            return

        # Reset future days to initial targets first
        for q in future_days:
            q.target_winners = INITIAL_QUOTA_TARGETS[q.day]
            q.save()

        # Distribute unused proportionally to future days, ensuring no negative
        total_future_initial = sum(INITIAL_QUOTA_TARGETS[q.day] for q in future_days)
        for q in future_days:
            proportion = INITIAL_QUOTA_TARGETS[q.day] / total_future_initial
            additional = math.floor(proportion * total_unused)
            q.target_winners += additional
            q.is_adjusted = True
            q.save()
        # Distribute any remainder to the last day
        total_after_dist = sum(q.target_winners for q in future_days)
        expected_future = total_future_initial + total_unused
        remainder = expected_future - total_after_dist
        if remainder > 0:
            future_days[-1].target_winners += remainder
            future_days[-1].save()
        # Now, ensure the total is 5500 by adjusting past days if necessary, but since past are fixed, adjust future proportionally
        total_current = sum(q.target_winners for q in quotas)
        diff = TOTAL_CAMPAIGN_WINNERS - total_current
        if diff != 0:
            # Adjust future days proportionally
            for q in future_days:
                adjust = math.ceil(abs(diff) / len(future_days))
                if diff > 0:
                    q.target_winners += adjust
                elif q.target_winners > adjust:
                    q.target_winners -= adjust
                q.save()
            # Fine tune
            current_total = sum(q.target_winners for q in quotas)
            final_diff = TOTAL_CAMPAIGN_WINNERS - current_total
            if final_diff != 0:
                future_days[-1].target_winners += final_diff
                future_days[-1].save()



    @staticmethod
    def initialize_quotas():
        """Initialize quotas with initial targets."""
        for day, target in INITIAL_QUOTA_TARGETS.items():
            Quota.objects.get_or_create(day=day, defaults={'target_winners': target})

    def __str__(self):
        return f"Day {self.day}: Target {self.target_winners}, Actual {self.actual_winners}, Status {self.status}"
