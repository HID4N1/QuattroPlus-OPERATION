
from django.db.models.signals import post_save, post_delete, post_migrate
from django.dispatch import receiver
from .models import CustomUser, PointOfSale, DailyPOSAssignment
from django.utils import timezone



@receiver(post_save, sender=DailyPOSAssignment)
@receiver(post_delete, sender=DailyPOSAssignment)
def update_pos_active_status_from_assignment(sender, instance, **kwargs):
    """
    Update PointOfSale.active based on today's assignments only.
    A POS is active if it has any active assignments for today.
    """
    update_pos_status_for_today()


@receiver(post_save, sender=CustomUser)
@receiver(post_delete, sender=CustomUser)
def update_pos_active_status(sender, instance, **kwargs):
    """
    Legacy signal for backward compatibility.
    Update PointOfSale.active based on daily assignments for today.
    """
    update_pos_status_for_today()



def _update_all_pos_status_for_date(date):
    """
    Centralized method to update POS active status for a specific date.
    A POS is active if it has any active assignments for that date.
    Only updates for the current date (today).
    """
    # Only update POS status for today's assignments
    today = timezone.now().date()
    if date != today:
        return  # Only process today's date
    
    # Get all POS that have active assignments for today
    pos_with_assignments = set(
        DailyPOSAssignment.objects.filter(
            date=date,
            is_active=True
        ).values_list('pos', flat=True).distinct()
    )
    
    # Update all POS based on whether they have assignments for today
    all_pos = PointOfSale.objects.all()
    
    for pos in all_pos:
        should_be_active = pos.id in pos_with_assignments
        
        if pos.active != should_be_active:
            pos.active = should_be_active
            pos.save(update_fields=['active'])


def update_pos_status_for_today():
    """
    Update POS active status based on today's assignments only.
    This is the main function to call for daily POS status updates.
    """
    _update_all_pos_status_for_date(timezone.now().date())
