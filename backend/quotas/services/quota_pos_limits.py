
from django.utils import timezone
from django.db import transaction
from django.db.models import Q
from users.models import PointOfSale
from quotas.models import Quota, PosLimit




def create_or_update_pos_limits_for_quota(quota):
    """
    Create or update POS limits for a given quota based on current active POS.
    
    This function:
    1. Gets all currently active POS
    2. Calculates equal distribution of quota targets across active POS
    3. Creates or updates PosLimit records for each active POS
    4. Handles redistribution when POS count changes
    
    Args:
        quota (Quota): The quota object to create/update POS limits for
    """
    # Check if all targets are zero/None
    all_targets_zero = (
        (quota.target_a is None or quota.target_a == 0) and
        (quota.target_b is None or quota.target_b == 0) and
        (quota.target_c is None or quota.target_c == 0)
    )
    
    if all_targets_zero:
        return  # No targets set, nothing to distribute
    
    active_pos = PointOfSale.objects.filter(active=True)
    num_active_pos = active_pos.count()
    
    if num_active_pos == 0:
        # No active POS, clear existing limits for this day
        PosLimit.objects.filter(day=quota.day).delete()
        return
    
    # Calculate equal distribution
    equal_limit_a = max(1, quota.target_a // num_active_pos) if quota.target_a > 0 else 0
    equal_limit_b = max(1, quota.target_b // num_active_pos) if quota.target_b > 0 else 0
    equal_limit_c = max(1, quota.target_c // num_active_pos) if quota.target_c > 0 else 0
    
    # Handle remainder distribution for better accuracy
    remainder_a = quota.target_a % num_active_pos if quota.target_a > 0 else 0
    remainder_b = quota.target_b % num_active_pos if quota.target_b > 0 else 0
    remainder_c = quota.target_c % num_active_pos if quota.target_c > 0 else 0
    
    with transaction.atomic():
        # Get existing PosLimit records for this day
        existing_limits = PosLimit.objects.filter(day=quota.day)
        
        # Create or update limits for each active POS
        for index, pos in enumerate(active_pos):
            # Distribute remainders to first few POS
            extra_a = 1 if index < remainder_a else 0
            extra_b = 1 if index < remainder_b else 0
            extra_c = 1 if index < remainder_c else 0
            
            limit_a = equal_limit_a + extra_a
            limit_b = equal_limit_b + extra_b
            limit_c = equal_limit_c + extra_c
            
            # Ensure minimum of 1 for each range that has targets
            if quota.target_a > 0:
                limit_a = max(1, limit_a)
            if quota.target_b > 0:
                limit_b = max(1, limit_b)
            if quota.target_c > 0:
                limit_c = max(1, limit_c)
            
            PosLimit.objects.update_or_create(
                day=quota.day,
                pos=pos,
                defaults={
                    'max_winners_a': limit_a,
                    'max_winners_b': limit_b,
                    'max_winners_c': limit_c,
                    'is_active': True
                }
            )
        
        # Deactivate limits for POS that are no longer active
        inactive_pos_ids = set(active_pos.values_list('id', flat=True))
        existing_limits.filter(~Q(pos_id__in=inactive_pos_ids)).update(is_active=False)


def redistribute_pos_limits_for_day(day):
    """
    Redistribute POS limits for a specific day when active POS changes.
    
    Args:
        day (date): The day to redistribute limits for
    """
    quota = Quota.objects.filter(day=day).first()
    if quota:
        create_or_update_pos_limits_for_quota(quota)


def cleanup_orphaned_pos_limits():
    """
    Clean up PosLimit records for days without corresponding quotas.
    """
    # Find PosLimit records without corresponding quotas
    orphaned_limits = PosLimit.objects.exclude(
        day__in=Quota.objects.values_list('day', flat=True)
    )
    count = orphaned_limits.count()
    orphaned_limits.delete()
    return count



def sync_pos_limits_for_all_quotas():
    """
    Sync POS limits for all existing quotas. Useful for initial setup or major changes.
    """
    quotas = Quota.objects.all()
    for quota in quotas:
        # Use direct database updates to avoid triggering save() method
        create_or_update_pos_limits_for_quota(quota)
    return quotas.count()
