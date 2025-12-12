
from django.utils import timezone
from django.db.models import Count
from games.models import Ticket
from users.models import PointOfSale, DailyPOSAssignment
from quotas.models import Quota, PosLimit




def get_pos_winner_limits(day, quota, equal_distribution=True):
    """
    Compute maximum allowed winners per POS per range (A/B/C) for a given day.

    Uses equal distribution by default, or proportional distribution based on ticket volume.
    Returns a dict: {pos_id: {'A': max_a, 'B': max_b, 'C': max_c}}
    """
    # Get POS that have daily assignments for this day (agents assigned to POS)
    active_pos = PointOfSale.objects.filter(
        active=True,
        daily_assignments__date=day,
        daily_assignments__is_active=True
    ).distinct()
    num_pos = active_pos.count()

    if num_pos == 0:
        # Fallback to all active POS if no daily assignments found
        active_pos = PointOfSale.objects.filter(active=True)
        num_pos = active_pos.count()
        
    if num_pos == 0:
        return {}

    pos_limits = {}

    if equal_distribution:
        # Equal distribution logic
        base_a = quota.target_a // num_pos
        base_b = quota.target_b // num_pos
        base_c = quota.target_c // num_pos
        
        remainder_a = quota.target_a % num_pos
        remainder_b = quota.target_b % num_pos
        remainder_c = quota.target_c % num_pos

        for i, pos in enumerate(active_pos):
            pos_limits[pos.id] = {
                'A': base_a + (1 if i < remainder_a else 0),
                'B': base_b + (1 if i < remainder_b else 0),
                'C': base_c + (1 if i < remainder_c else 0)
            }
    else:
        # Proportional distribution based on ticket volume
        # Get ticket counts per POS for the day
        ticket_counts = Ticket.objects.filter(
            game__game_date=day
        ).values('pos').annotate(count=Count('pos')).order_by('pos')

        # Convert to dict for easy lookup
        pos_ticket_counts = {item['pos']: item['count'] for item in ticket_counts}

        # Calculate total tickets across all POS
        total_tickets = sum(pos_ticket_counts.values())

        if total_tickets > 0:
            for pos in active_pos:
                pos_id = pos.id
                ticket_count = pos_ticket_counts.get(pos_id, 0)
                if ticket_count > 0:
                    proportion = ticket_count / total_tickets
                    pos_limits[pos_id] = {
                        'A': max(1, int(quota.target_a * proportion)),
                        'B': max(1, int(quota.target_b * proportion)),
                        'C': max(1, int(quota.target_c * proportion))
                    }
                else:
                    # No tickets from this POS yet, use equal split
                    pos_limits[pos_id] = {
                        'A': max(1, quota.target_a // num_pos),
                        'B': max(1, quota.target_b // num_pos),
                        'C': max(1, quota.target_c // num_pos)
                    }
        else:
            # No ticket data, equal split across all POS
            equal_a = max(1, quota.target_a // num_pos)
            equal_b = max(1, quota.target_b // num_pos)
            equal_c = max(1, quota.target_c // num_pos)
            for pos in active_pos:
                pos_limits[pos.id] = {
                    'A': equal_a,
                    'B': equal_b,
                    'C': equal_c
                }

    return pos_limits


def get_pos_current_winners(day, pos_id):
    """
    Get current winners count per range for a POS on a given day.
    Returns dict: {'A': count_a, 'B': count_b, 'C': count_c}
    """
    from games.models import Winner

    winners = Winner.objects.filter(
        ticket__game__game_date=day,
        ticket__pos_id=pos_id
    )

    counts = {
        'A': winners.filter(gift__range='A').count(),
        'B': winners.filter(gift__range='B').count(),
        'C': winners.filter(gift__range='C').count()
    }

    return counts


def check_pos_capacity(day, pos_id, gift_range, quota):
    """
    Check if POS has capacity for another winner in the given range.
    Returns True if capacity available, False if exceeded.
    """
    limits = get_pos_winner_limits(day, quota)
    current = get_pos_current_winners(day, pos_id)

    pos_limit = limits.get(pos_id, {}).get(gift_range, 0)
    pos_current = current.get(gift_range, 0)

    return pos_current < pos_limit
