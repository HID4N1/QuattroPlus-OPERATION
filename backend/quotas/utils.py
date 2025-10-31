from .models import Quota
from cores.constants import TOTAL_CAMPAIGN_WINNERS, GIFT_RANGES, INITIAL_QUOTA_TARGETS
from games.models import Winner, Ticket
import math

def calculate_gift_ratios():
    """
    Calculate current gift range ratios from winners.
    """
    winners = Winner.objects.all()
    total_winners = winners.count()
    if total_winners == 0:
        return {'A': 0, 'B': 0, 'C': 0}

    ratios = {}
    for range_key, range_val in GIFT_RANGES.items():
        if range_val['max'] == float('inf'):
            count = winners.filter(ticket__stake__gte=range_val['min']).count()
        else:
            count = winners.filter(ticket__stake__gte=range_val['min'], ticket__stake__lt=range_val['max']).count()
        ratios[range_key] = count / total_winners
    return ratios

def redistribute_quotas():
    """
    Wrapper to call Quota.redistribute_unused_quotas()
    """
    Quota.redistribute_unused_quotas()

def get_campaign_projection():
    """
    Get projected quotas for the entire campaign.
    """
    quotas = Quota.objects.all().order_by('day')
    projection = []
    for q in quotas:
        projection.append({
            'day': q.day,
            'target': q.target_winners,
            'actual': q.actual_winners,
            'status': q.status,
            'unused': q.unused_quotas,
            'carry_forward': q.carry_forward,
            'is_adjusted': q.is_adjusted,
            'carry_forward_available': q.carry_forward_available
        })
    return projection

def manual_redistribute(unused_day, target_days, amounts):
    """
    Manually redistribute unused quotas from one day to specified days.
    """
    try:
        source_quota = Quota.objects.get(day=unused_day)
        unused = source_quota.unused_quotas
        if sum(amounts) > unused:
            raise ValueError("Cannot redistribute more than unused quotas.")

        for day, amount in zip(target_days, amounts):
            target_quota = Quota.objects.get(day=day)
            target_quota.target_winners += amount
            target_quota.is_adjusted = True
            target_quota.save()

        source_quota.carry_forward_available = False  # Mark as used
        source_quota.save()
    except Quota.DoesNotExist:
        raise ValueError("Invalid day specified.")

def adjust_day_quota(day, new_target):
    """
    Manually adjust a day's quota target.
    """
    quota = Quota.objects.get(day=day)
    quota.target_winners = new_target
    quota.is_adjusted = True
    quota.save()

def get_current_status():
    """
    Get real-time quota states.
    """
    quotas = Quota.objects.all().order_by('day')
    status = []
    for q in quotas:
        q.update_actual_winners()  # Update actuals
        status.append({
            'day': q.day,
            'target': q.target_winners,
            'actual': q.actual_winners,
            'status': q.status,
            'is_active': q.is_active,
            'is_completed': q.is_completed,
            'is_adjusted': q.is_adjusted,
            'carry_forward_available': q.carry_forward_available
        })
    return status

def ensure_total_winners():
    """
    Ensure total targets sum to 5,500 by setting to initial targets.
    """
    quotas = Quota.objects.all().order_by('day')
    for q in quotas:
        q.target_winners = INITIAL_QUOTA_TARGETS[q.day]
        q.save()
    # Verify total
    total = sum(q.target_winners for q in quotas)
    if total != TOTAL_CAMPAIGN_WINNERS:
        # Adjust proportionally
        diff = TOTAL_CAMPAIGN_WINNERS - total
        for q in quotas:
            proportion = q.target_winners / total
            adjust = round(diff * proportion)
            q.target_winners += adjust
            q.save()
        # Fine-tune
        current_total = sum(q.target_winners for q in quotas)
        remaining_diff = TOTAL_CAMPAIGN_WINNERS - current_total
        if remaining_diff != 0:
            last_quota = quotas.order_by('-day').first()
            last_quota.target_winners += remaining_diff
            last_quota.save()
