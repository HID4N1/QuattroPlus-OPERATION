from .models import Quota
from cores.constants import GIFT_RANGES, RANGE_PERCENTAGES
from games.models import Winner, Ticket, Gift
from django.db.models import Sum
import math
import datetime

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
            'day': q.day.isoformat(),
            'target': q.target,
            'target_a': q.target_a,
            'target_b': q.target_b,
            'target_c': q.target_c,
            'actual': q.actual,
            'actual_a': q.actual_a,
            'actual_b': q.actual_b,
            'actual_c': q.actual_c,
            'status': q.status,
            'unused': q.unused_quotas,
            'carry_forward': q.carry_forward,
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
            target_quota.target += amount
            target_quota.status = 'adjusted'
            target_quota.save()

        source_quota.carry_forward_available = False  # Mark as used
        source_quota.save()
    except Quota.DoesNotExist:
        raise ValueError("Invalid day specified.")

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
            'target': q.target,
            'target_a': q.target_a,
            'target_b': q.target_b,
            'target_c': q.target_c,
            'actual': q.actual,
            'actual_a': q.actual_a,
            'actual_b': q.actual_b,
            'actual_c': q.actual_c,
            'status': q.status,
            'is_active': q.is_active,
            'is_completed': q.is_completed,
            'carry_forward_available': q.carry_forward_available
        })
    return status


def ensure_total_winners():
    """
    Ensure total targets sum to campaign total by distributing evenly across days.
    The total campaign winners is the sum of all gift stock quantities.
    """
    total_winners = Gift.objects.aggregate(total=Sum('stock_quantity'))['total'] or 0

    quotas = Quota.objects.all().order_by('day')
    num_days = quotas.count()
    if num_days == 0:
        return

    base_target = total_winners // num_days
    remainder = total_winners % num_days

    for i, q in enumerate(quotas):
        q.target = base_target + (1 if i < remainder else 0)
        q.save()

def adjust_day_quota(day, new_target):
    """
    Adjust the target for a given day.
    """
    try:
        if isinstance(day, int):
            quota = Quota.objects.get(day=day)
        else:
            quota = Quota.objects.get(day=day)
        quota.target = new_target
        quota.status = 'adjusted'
        quota.save()
    except Quota.DoesNotExist:
        raise ValueError("Quota not found")
