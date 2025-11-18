from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from .models import CustomUser, PointOfSale

@receiver(post_save, sender=CustomUser)
@receiver(post_delete, sender=CustomUser)
def update_pos_active_status(sender, instance, **kwargs):
    """
    Update PointOfSale.active based on whether it has agents assigned.
    """
    if instance.point_of_sale:
        pos = instance.point_of_sale
        has_agents = pos.agents.exists()
        if pos.active != has_agents:
            pos.active = has_agents
            pos.save()
