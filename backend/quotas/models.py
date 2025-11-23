from django.db import models
from django.core.exceptions import ValidationError
from django.utils import timezone
from cores.models import BaseModel
from cores.constants import INITIAL_QUOTA_TARGETS, TOTAL_CAMPAIGN_WINNERS, GIFT_RANGES, POS_TRAFFIC_MULTIPLIERS, RANGE_PERCENTAGES
from games.models import Winner
from users.models import PointOfSale
import math
import datetime

class DailyActivePOS(BaseModel):
    """
    Tracks active POS for each day, assigned manually.
    """
    day = models.PositiveIntegerField()
    pos = models.ForeignKey(PointOfSale, on_delete=models.CASCADE)

    class Meta:
        unique_together = ('day', 'pos')
        ordering = ['day', 'pos']

    def clean(self):
        if not (1 <= self.day <= 14):
            raise ValidationError("Day must be between 1 and 14.")

    def __str__(self):
        return f"Day {self.day} - {self.pos.name}"

class Quota(BaseModel):
    """
    Model representing daily quota for winners, optionally per POS.
    """
    day = models.PositiveIntegerField()  # Day 1 to 14
    pos = models.ForeignKey(PointOfSale, on_delete=models.CASCADE, null=True, blank=True)  # Null for global quotas
    target_winners = models.IntegerField(default=0)  # Allow negative temporarily during adjustment
    target_a = models.IntegerField(default=0)  # Target for range A (50+)
    target_b = models.IntegerField(default=0)  # Target for range B (10-50)
    target_c = models.IntegerField(default=0)  # Target for range C (5-10)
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
    is_production = models.BooleanField(default=False)  # True for production quotas, False for development

    class Meta:
        ordering = ['day']
        unique_together = ('day', 'pos')  # Ensure unique per day per POS (or global if pos=null)

    def clean(self):
        if not (1 <= self.day <= 14):
            raise ValidationError("Day must be between 1 and 14.")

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

    @property
    def actual_a(self):
        """Actual winners in range A."""
        from cores.constants import CAMPAIGN_START_DATE, DEV_CAMPAIGN_START_DATE
        start_date = DEV_CAMPAIGN_START_DATE if not self.is_production else CAMPAIGN_START_DATE
        campaign_date = start_date + timezone.timedelta(days=self.day - 1)
        queryset = Winner.objects.filter(ticket__game__game_date=campaign_date, ticket__stake__gte=GIFT_RANGES['A']['min'])
        if self.pos:
            queryset = queryset.filter(ticket__pos=self.pos)
        return queryset.count()

    @property
    def actual_b(self):
        """Actual winners in range B."""
        from cores.constants import CAMPAIGN_START_DATE, DEV_CAMPAIGN_START_DATE
        start_date = DEV_CAMPAIGN_START_DATE if not self.is_production else CAMPAIGN_START_DATE
        campaign_date = start_date + timezone.timedelta(days=self.day - 1)
        queryset = Winner.objects.filter(
            ticket__game__game_date=campaign_date,
            ticket__stake__gte=GIFT_RANGES['B']['min'],
            ticket__stake__lt=GIFT_RANGES['B']['max']
        )
        if self.pos:
            queryset = queryset.filter(ticket__pos=self.pos)
        return queryset.count()

    @property
    def actual_c(self):
        """Actual winners in range C."""
        from cores.constants import CAMPAIGN_START_DATE, DEV_CAMPAIGN_START_DATE
        start_date = DEV_CAMPAIGN_START_DATE if not self.is_production else CAMPAIGN_START_DATE
        campaign_date = start_date + timezone.timedelta(days=self.day - 1)
        queryset = Winner.objects.filter(
            ticket__game__game_date=campaign_date,
            ticket__stake__gte=GIFT_RANGES['C']['min'],
            ticket__stake__lt=GIFT_RANGES['C']['max']
        )
        if self.pos:
            queryset = queryset.filter(ticket__pos=self.pos)
        return queryset.count()

    def update_actual_winners(self):
        """Update actual winners from Winner model for this day, optionally per POS."""
        # Count winners from all games on this campaign day, filtered by POS if set
        from cores.constants import CAMPAIGN_START_DATE, DEV_CAMPAIGN_START_DATE
        start_date = DEV_CAMPAIGN_START_DATE if not self.is_production else CAMPAIGN_START_DATE
        campaign_date = start_date + timezone.timedelta(days=self.day - 1)
        queryset = Winner.objects.filter(ticket__game__game_date=campaign_date)
        if self.pos:
            queryset = queryset.filter(ticket__pos=self.pos)
        self.actual_winners = queryset.count()
        self.save()

    @staticmethod
    def update_statuses():
        """
        Update quota statuses based on current date.
        Set past days to 'closed'.
        """
        from cores.constants import CAMPAIGN_START_DATE, DEV_CAMPAIGN_START_DATE
        today = timezone.now().date()
        # Determine if production or dev
        is_production = Quota.objects.exists() and Quota.objects.first().is_production
        start_date = CAMPAIGN_START_DATE if is_production else DEV_CAMPAIGN_START_DATE
        current_day = (today - start_date).days + 1
        # Close past days
        Quota.objects.filter(day__lt=current_day, status='active').update(status='closed')

    @staticmethod
    def redistribute_unused_quotas():
        """
        Redistribute unused quotas from past days to future days, per POS or globally.
        Maintain decreasing trend, total winners, and gift ratios.
        """
        from cores.constants import DEV_INITIAL_QUOTA_TARGETS, DEV_TOTAL_CAMPAIGN_WINNERS

        # First, update statuses
        Quota.update_statuses()

        # Update carry_forward_available for all quotas
        for q in Quota.objects.all():
            q.carry_forward_available = q.unused_quotas > 0
            q.save()

        # Determine if production or dev based on existing quotas (assume consistent)
        sample_quota = Quota.objects.first()
        if sample_quota:
            is_production = sample_quota.is_production
        else:
            is_production = False  # Default to dev if no quotas

        # Choose constants based on is_production
        if is_production:
            quota_targets = INITIAL_QUOTA_TARGETS
            total_winners = TOTAL_CAMPAIGN_WINNERS
        else:
            quota_targets = DEV_INITIAL_QUOTA_TARGETS
            total_winners = DEV_TOTAL_CAMPAIGN_WINNERS

        # Group quotas by POS (None for global)
        pos_groups = {}
        for quota in Quota.objects.all():
            key = quota.pos.id if quota.pos else None
            if key not in pos_groups:
                pos_groups[key] = []
            pos_groups[key].append(quota)

        for pos_id, quotas in pos_groups.items():
            quotas.sort(key=lambda q: q.day)
            total_unused = sum(q.unused_quotas for q in quotas if q.day < 14)  # Up to day 13

            if total_unused == 0:
                continue

            future_days = [q for q in quotas if q.day > 1 and q.status != 'closed']
            if not future_days:
                continue

            # Reset future days to initial targets, scaled by POS traffic if applicable, and split by ranges
            for q in future_days:
                base_target = quota_targets[q.day]
                multiplier = 1.0
                if q.pos and q.pos.id in POS_TRAFFIC_MULTIPLIERS and q.day in POS_TRAFFIC_MULTIPLIERS[q.pos.id]:
                    multiplier = POS_TRAFFIC_MULTIPLIERS[q.pos.id][q.day]
                q.target_winners = int(base_target * multiplier)
                # Split into ranges
                q.target_a = int(q.target_winners * RANGE_PERCENTAGES['A'])
                q.target_b = int(q.target_winners * RANGE_PERCENTAGES['B'])
                q.target_c = q.target_winners - q.target_a - q.target_b  # Ensure sum
                q.save()

            # Distribute unused proportionally to future days, prioritizing high-traffic days
            total_future_initial = sum(q.target_winners for q in future_days)
            for q in future_days:
                proportion = q.target_winners / total_future_initial if total_future_initial > 0 else 0
                additional = math.floor(proportion * total_unused)
                q.target_winners += additional
                # Redistribute additional across ranges proportionally
                q.target_a += int(additional * RANGE_PERCENTAGES['A'])
                q.target_b += int(additional * RANGE_PERCENTAGES['B'])
                q.target_c += additional - (q.target_a - int((q.target_winners - additional) * RANGE_PERCENTAGES['A'])) - (q.target_b - int((q.target_winners - additional) * RANGE_PERCENTAGES['B']))
                q.is_adjusted = True
                q.save()
            # Distribute any remainder to the highest-traffic future day
            total_after_dist = sum(q.target_winners for q in future_days)
            expected_future = total_future_initial + total_unused
            remainder = expected_future - total_after_dist
            if remainder > 0:
                # Find day with highest traffic multiplier
                best_day = max(future_days, key=lambda q: POS_TRAFFIC_MULTIPLIERS.get(q.pos.id if q.pos else None, {}).get(q.day, 1.0))
                best_day.target_winners += remainder
                best_day.target_a += int(remainder * RANGE_PERCENTAGES['A'])
                best_day.target_b += int(remainder * RANGE_PERCENTAGES['B'])
                best_day.target_c += remainder - (best_day.target_a - int((best_day.target_winners - remainder) * RANGE_PERCENTAGES['A'])) - (best_day.target_b - int((best_day.target_winners - remainder) * RANGE_PERCENTAGES['B']))
                best_day.save()
            # Ensure total per POS group sums to proportional share of total_winners
            total_current = sum(q.target_winners for q in quotas)
            pos_share = total_winners // len(pos_groups) if pos_groups else total_winners
            diff = pos_share - total_current
            if diff != 0:
                # Adjust future days proportionally
                for q in future_days:
                    adjust = math.ceil(abs(diff) / len(future_days))
                    if diff > 0:
                        q.target_winners += adjust
                        q.target_a += int(adjust * RANGE_PERCENTAGES['A'])
                        q.target_b += int(adjust * RANGE_PERCENTAGES['B'])
                        q.target_c += adjust - (q.target_a - int((q.target_winners - adjust) * RANGE_PERCENTAGES['A'])) - (q.target_b - int((q.target_winners - adjust) * RANGE_PERCENTAGES['B']))
                    elif q.target_winners > adjust:
                        q.target_winners -= adjust
                        q.target_a -= int(adjust * RANGE_PERCENTAGES['A'])
                        q.target_b -= int(adjust * RANGE_PERCENTAGES['B'])
                        q.target_c -= adjust - (q.target_a - int((q.target_winners + adjust) * RANGE_PERCENTAGES['A'])) - (q.target_b - int((q.target_winners + adjust) * RANGE_PERCENTAGES['B']))
                    q.save()
                # Fine tune
                current_total = sum(q.target_winners for q in quotas)
                final_diff = pos_share - current_total
                if final_diff != 0:
                    future_days[-1].target_winners += final_diff
                    future_days[-1].target_a += int(final_diff * RANGE_PERCENTAGES['A'])
                    future_days[-1].target_b += int(final_diff * RANGE_PERCENTAGES['B'])
                    future_days[-1].target_c += final_diff - (future_days[-1].target_a - int((future_days[-1].target_winners - final_diff) * RANGE_PERCENTAGES['A'])) - (future_days[-1].target_b - int((future_days[-1].target_winners - final_diff) * RANGE_PERCENTAGES['B']))
                    future_days[-1].save()



    @staticmethod
    def initialize_quotas(is_production=False):
        """Initialize quotas with initial targets, always create global quotas, and per-POS if POS exist."""
        from users.models import PointOfSale
        from cores.constants import DEV_TOTAL_CAMPAIGN_WINNERS, DEV_INITIAL_QUOTA_TARGETS
        poss = PointOfSale.objects.all()

        # Choose constants based on is_production
        if is_production:
            quota_targets = INITIAL_QUOTA_TARGETS
            total_winners = TOTAL_CAMPAIGN_WINNERS
        else:
            quota_targets = DEV_INITIAL_QUOTA_TARGETS
            total_winners = DEV_TOTAL_CAMPAIGN_WINNERS

        # Always create global quotas
        for day, target in quota_targets.items():
            target_a = int(target * RANGE_PERCENTAGES['A'])
            target_b = int(target * RANGE_PERCENTAGES['B'])
            target_c = target - target_a - target_b
            quota, created = Quota.objects.get_or_create(day=day, pos=None, defaults={
                'target_winners': target,
                'target_a': target_a,
                'target_b': target_b,
                'target_c': target_c,
                'is_production': is_production
            })
            if not created:
                quota.target_winners = target
                quota.target_a = target_a
                quota.target_b = target_b
                quota.target_c = target_c
                quota.is_production = is_production
                quota.save()

        # If POS exist, also create per-POS quotas
        if poss.exists():
            for day, base_target in quota_targets.items():
                active_pos = DailyActivePOS.objects.filter(day=day).select_related('pos')
                if not active_pos.exists():
                    continue  # Skip if no active POS for day
                active_pos_list = list(active_pos)
                # Calculate normalized multipliers for fair distribution
                multipliers = [POS_TRAFFIC_MULTIPLIERS.get(pos.pos.id, {}).get(day, 1.0) for pos in active_pos_list]
                total_multiplier = sum(multipliers)
                if total_multiplier == 0:
                    multipliers = [1.0] * len(active_pos_list)
                    total_multiplier = len(active_pos_list)
                # Distribute base_target proportionally
                for i, active_pos_entry in enumerate(active_pos_list):
                    proportion = multipliers[i] / total_multiplier
                    target = int(base_target * proportion)
                    target_a = int(target * RANGE_PERCENTAGES['A'])
                    target_b = int(target * RANGE_PERCENTAGES['B'])
                    target_c = target - target_a - target_b
                    quota, created = Quota.objects.get_or_create(day=day, pos=active_pos_entry.pos, defaults={
                        'target_winners': target,
                        'target_a': target_a,
                        'target_b': target_b,
                        'target_c': target_c,
                        'is_production': is_production
                    })
                    if not created:
                        quota.target_winners = target
                        quota.target_a = target_a
                        quota.target_b = target_b
                        quota.target_c = target_c
                        quota.is_production = is_production
                        quota.save()

    def __str__(self):
        pos_str = f"POS {self.pos.name}" if self.pos else "Global"
        return f"{pos_str} - Day {self.day}: Target {self.target_winners}, Actual {self.actual_winners}, Status {self.status}"
