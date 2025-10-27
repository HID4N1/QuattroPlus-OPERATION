from django.db import models
from django.core.exceptions import ValidationError
from django.utils import timezone
from cores.models import BaseModel
from cores.constants import GAME_RULES, GIFT_RANGES
from users.models import CustomUser

class Game(BaseModel):
    """
    Model representing a game instance.
    """
    game_date = models.DateField(unique=True)
    drawn_numbers = models.JSONField(null=True, blank=True)  # List of 4 numbers
    status = models.CharField(max_length=20, choices=[('active', 'Active'), ('completed', 'Completed')], default='active')

    def draw_numbers(self):
        """
        Draw 4 random numbers from GAME_RULES number pool.
        """
        import random
        self.drawn_numbers = random.sample(GAME_RULES['number_pool'], GAME_RULES['draw_count'])
        self.status = 'completed'
        self.save()

    def __str__(self):
        return f"Game on {self.game_date} - {self.status}"

class Ticket(BaseModel):
    """
    Model representing a ticket purchased by an agent for a player using external ticket info.
    """
    agent = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='tickets')
    external_ticket_number = models.CharField(max_length=20, unique=True)  # Ticket number from external game for player identification
    numbers = models.JSONField()  # List of numbers selected by agent for our game
    stake = models.DecimalField(max_digits=10, decimal_places=2)  # Price from external ticket
    game = models.ForeignKey(Game, on_delete=models.CASCADE, related_name='tickets')

    class Meta:
        pass

    def clean(self):
        # Validate numbers count
        if len(self.numbers) != GAME_RULES['draw_count']:
            raise ValidationError(f"Ticket must have exactly {GAME_RULES['draw_count']} numbers.")
        # Validate numbers are in pool
        if not all(num in GAME_RULES['number_pool'] for num in self.numbers):
            raise ValidationError("All numbers must be in the allowed pool.")
        # Validate stake is in GIFT_RANGES
        valid_stakes = [range_dict['min'] for range_dict in GIFT_RANGES.values()]
        if self.stake not in valid_stakes:
            raise ValidationError("Stake must be in allowed ranges.")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Ticket {self.external_ticket_number} by {self.agent.username} for game {self.game.game_date}"

class Gift(BaseModel):
    """
    Model representing a gift item.
    """
    range = models.CharField(max_length=1, choices=[('A', 'A'), ('B', 'B'), ('C', 'C')])
    name = models.CharField(max_length=100)
    stock_quantity = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"Gift: {self.name} ({self.range}) - Stock: {self.stock_quantity}"


class Winner(BaseModel):
    """
    Model representing a winner.
    """
    ticket = models.OneToOneField(Ticket, on_delete=models.CASCADE, related_name='winner')
    matches_count = models.IntegerField()
    gift = models.ForeignKey(Gift, on_delete=models.CASCADE, null=True, blank=True)
    gift_claimed = models.BooleanField(default=False)
    claimed_at = models.DateTimeField(null=True, blank=True)

    def determine_gift_range(self):
        """
        Determine the gift range based on the ticket stake.
        """
        stake = self.ticket.stake
        if stake >= GIFT_RANGES['A']['min']:
            return 'A'
        elif stake >= GIFT_RANGES['B']['min']:
            return 'B'
        else:
            return 'C'

    def assign_gift(self):
        """
        Assign a gift based on the range, if not already assigned.
        Decrement stock, mark as claimed, and track history.
        """
        if not self.gift:
            gift_range = self.determine_gift_range()
            # Assign the first available gift in the range with stock > 0
            gift = Gift.objects.filter(range=gift_range, stock_quantity__gt=0).first()
            if gift:
                self.gift = gift
                # Decrement stock immediately
                gift.stock_quantity -= 1
                gift.save()
                # Mark as claimed
                self.gift_claimed = True
                self.claimed_at = timezone.now()
                # Track stock change
                from analytics.models import GiftStockHistory
                GiftStockHistory.objects.create(
                    gift=gift,
                    change_amount=-1,
                    reason='assignment'
                )

    def save(self, *args, **kwargs):
        self.assign_gift()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Winner: {self.ticket.agent.username} - Gift: {self.gift.name if self.gift else 'None'}"
