from django.db import models
from django.contrib.auth.models import AbstractUser

# Create your models here.


class PointOfSale(models.Model):
    """
    Model representing a point of sale location.
    """
    name = models.CharField(max_length=100)
    adress = models.CharField(max_length=255)  # Note: Typo in 'adress', should be 'address'

    def __str__(self):
        return self.name


class CustomUser(AbstractUser):
    """
    Custom user model extending Django's AbstractUser.
    Includes role-based hierarchy: Admin manages supervisors, supervisors manage agents.
    """
    class Roles(models.TextChoices):
        ADMIN = "ADMIN", "Admin"
        SUPERVISOR = "SUPERVISOR", "Supervisor"
        AGENT = "AGENT", "Agent"

    role = models.CharField(max_length=20, choices=Roles.choices, default=Roles.ADMIN)
    phone_number = models.CharField(max_length=15, unique=True)
    point_of_sale = models.ForeignKey(PointOfSale, on_delete=models.CASCADE, null=True, blank=True, related_name='agents')
    supervisor = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='agents')  # For agents, links to their supervisor

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"
