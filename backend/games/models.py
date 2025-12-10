from django.db import models
from django.core.exceptions import ValidationError
from django.utils import timezone
from cores.models import BaseModel
from cores.constants import GAME_RULES, GIFT_RANGES
from users.models import CustomUser, PointOfSale

class Game(BaseModel):
    """
    Model representing a game instance.
    """
    game_date = models.DateField()
    drawn_numbers = models.JSONField(null=True, blank=True)  
    status = models.CharField(max_length=20, choices=[('active', 'Active'), ('completed', 'Completed')], default='active')

    def draw_numbers(self):
        """
        Draw 4 random numbers from GAME_RULES number pool.
        If target winners is hit, ensure drawn numbers do not match the ticket's chosen numbers.
        For Quatro Plus: min_matches=2, order doesn't matter.
        For Classic Quatro: min_matches=4, order matters (exact match).
        """
        import random
        from quotas.models import Quota
        from quotas.services.pos_limits import check_pos_capacity
        from django.utils import timezone

        # Determine game mode
        is_quatro_plus = self.ticket.Is_quatro_plus
        min_matches = 2 if is_quatro_plus else 4

        # Check quota for today's date - always use global quota (pos=None)
        today = timezone.now().date()

        try:
            # Always use global quota (no pos field anymore)
            quota = Quota.objects.get(day=today)
        except Quota.DoesNotExist:
            # For testing, create global quota if not exists with default targets
            quota = Quota.objects.get_or_create(day=today, defaults={
                'target': 25,
                'target_a': 2,
                'target_b': 7,
                'target_c': 16
            })[0]

        # Determine potential gift range based on stake
        stake = self.ticket.stake
        if stake >= GIFT_RANGES['A']['min']:
            potential_gift_range = 'A'
        elif stake >= GIFT_RANGES['B']['min']:
            potential_gift_range = 'B'
        else:
            potential_gift_range = 'C'

        # Check if the potential range's target is hit
        range_actual = getattr(quota, f'actual_{potential_gift_range.lower()}')
        range_target = getattr(quota, f'target_{potential_gift_range.lower()}')
        if range_actual >= range_target:
            # Target winners hit, draw numbers that do not match the ticket's numbers
            if is_quatro_plus:
                # Quatro Plus: avoid set intersection >= min_matches
                ticket_numbers = set(self.ticket.numbers)
                available_numbers = [num for num in GAME_RULES['number_pool'] if num not in ticket_numbers]
                if len(available_numbers) >= GAME_RULES['draw_count']:
                    self.drawn_numbers = random.sample(available_numbers, GAME_RULES['draw_count'])
                else:
                    # If not enough non-matching numbers, draw from all but avoid winning match
                    attempts = 0
                    while attempts < 100:
                        candidate = random.sample(GAME_RULES['number_pool'], GAME_RULES['draw_count'])
                        if len(set(candidate) & ticket_numbers) < min_matches:
                            self.drawn_numbers = candidate
                            break
                        attempts += 1
                    else:
                        # Fallback: draw normally
                        self.drawn_numbers = random.sample(GAME_RULES['number_pool'], GAME_RULES['draw_count'])
            else:
                # Classic Quatro: avoid exact match (order matters)
                attempts = 0
                while attempts < 100:
                    candidate = random.sample(GAME_RULES['number_pool'], GAME_RULES['draw_count'])
                    if candidate != self.ticket.numbers:
                        self.drawn_numbers = candidate
                        break
                    attempts += 1
                else:
                    # Fallback: draw normally (should be rare)
                    self.drawn_numbers = random.sample(GAME_RULES['number_pool'], GAME_RULES['draw_count'])
        else:
            # Normal draw
            self.drawn_numbers = random.sample(GAME_RULES['number_pool'], GAME_RULES['draw_count'])

        self.status = 'completed'
        self.save()
        # Update winning_numbers for the ticket
        self.ticket.winning_numbers = self.drawn_numbers
        self.ticket.save()

        # Check if ticket won
        if is_quatro_plus:
            matches = len(set(self.ticket.numbers) & set(self.drawn_numbers))
            won = matches >= min_matches
        else:
            # Classic Quatro: exact match required
            won = self.ticket.numbers == self.drawn_numbers
            matches = GAME_RULES['draw_count'] if won else 0

        if won:
            # Determine gift range
            stake = self.ticket.stake
            if stake >= GIFT_RANGES['A']['min']:
                gift_range = 'A'
            elif stake >= GIFT_RANGES['B']['min']:
                gift_range = 'B'
            else:
                gift_range = 'C'

            # Check if this range's target is already hit
            range_actual = getattr(quota, f'actual_{gift_range.lower()}')
            range_target = getattr(quota, f'target_{gift_range.lower()}')
            if range_actual >= range_target:
                won = False  # Prevent win if target hit
            else:
                # Check POS capacity for this range
                pos_id = self.ticket.pos_id if self.ticket.pos else None
                if pos_id and not check_pos_capacity(today, pos_id, gift_range, quota):
                    # POS capacity exceeded, force losing draw
                    won = False
                    # Redraw numbers to ensure loss
                    if is_quatro_plus:
                        # Avoid set intersection >= min_matches
                        ticket_numbers = set(self.ticket.numbers)
                        available_numbers = [num for num in GAME_RULES['number_pool'] if num not in ticket_numbers]
                        if len(available_numbers) >= GAME_RULES['draw_count']:
                            self.drawn_numbers = random.sample(available_numbers, GAME_RULES['draw_count'])
                        else:
                            attempts = 0
                            while attempts < 100:
                                candidate = random.sample(GAME_RULES['number_pool'], GAME_RULES['draw_count'])
                                if len(set(candidate) & ticket_numbers) < min_matches:
                                    self.drawn_numbers = candidate
                                    break
                                attempts += 1
                            else:
                                # Fallback
                                self.drawn_numbers = random.sample(GAME_RULES['number_pool'], GAME_RULES['draw_count'])
                    else:
                        # Avoid exact match
                        attempts = 0
                        while attempts < 100:
                            candidate = random.sample(GAME_RULES['number_pool'], GAME_RULES['draw_count'])
                            if candidate != self.ticket.numbers:
                                self.drawn_numbers = candidate
                                break
                            attempts += 1
                        else:
                            # Fallback
                            self.drawn_numbers = random.sample(GAME_RULES['number_pool'], GAME_RULES['draw_count'])

                    # Update winning_numbers for the ticket
                    self.ticket.winning_numbers = self.drawn_numbers
                    self.ticket.save()
                    self.save()
                else:
                    if Gift.objects.filter(range=gift_range, stock_quantity__gt=0).exists():
                        # Create winner
                        Winner.objects.create(ticket=self.ticket, matches_count=matches)
                        quota.actual += 1
                        if gift_range == 'A':
                            quota.actual_a += 1
                        elif gift_range == 'B':
                            quota.actual_b += 1
                        elif gift_range == 'C':
                            quota.actual_c += 1

                        # Check if all range targets are now hit
                        if (quota.actual_a >= quota.target_a and
                            quota.actual_b >= quota.target_b and
                            quota.actual_c >= quota.target_c):
                            quota.status = 'completed'

                        quota.save()
                    # Else, no gift available, no winner created

    def __str__(self):
        return f"Game on {self.game_date} - {self.status}"

class Ticket(BaseModel):
    """
    Model representing a ticket purchased by an agent for a player using external ticket info.
    """
    agent = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='tickets')
    external_ticket_number = models.CharField(max_length=50, unique=True)  # Ticket number from external game for player identification
    numbers = models.JSONField()  # List of numbers selected by agent for our game
    stake = models.DecimalField(max_digits=10, decimal_places=2)  # Price from external ticket
    CRC = models.CharField(max_length=64,null=True, blank=True)  #CRC from external ticket
    Detaillant = models.CharField(max_length=100, null=True, blank=True)  # Retailer info from external ticket
    game = models.OneToOneField(Game, on_delete=models.CASCADE, related_name='ticket')
    winning_numbers = models.JSONField(null=True, blank=True)  # Drawn numbers from the game
    pos = models.ForeignKey(PointOfSale, on_delete=models.CASCADE, null=True, blank=True)  # POS of the agent
    phone_number = models.CharField(max_length=15, null=True, blank=True)  # Player's phone number
    age_verified = models.BooleanField(default=False)  # Age verification for the player
    Is_quatro_plus = models.BooleanField(default=False) #mise +7,5 and the game quttro plus

    class Meta:
        pass

    def clean(self):
        # Validate numbers count
        if len(self.numbers) != GAME_RULES['draw_count']:
            raise ValidationError(f"Ticket must have exactly {GAME_RULES['draw_count']} numbers. Provided: {len(self.numbers)}.")
        # Validate numbers are in pool
        invalid_numbers = [num for num in self.numbers if num not in GAME_RULES['number_pool']]
        if invalid_numbers:
            raise ValidationError(f"All numbers must be in the allowed pool {GAME_RULES['number_pool']}. Invalid numbers: {invalid_numbers}.")
        # Validate stake is in GIFT_RANGES - allow any stake >= min of any range
        min_stakes = [range_dict['min'] for range_dict in GIFT_RANGES.values()]
        if self.stake < min(min_stakes):
            raise ValidationError(f"Stake must be at least {min(min_stakes)}. Provided stake: {self.stake}.")
        # Validate external_ticket_number is not empty after strip
        if self.external_ticket_number:
            stripped = self.external_ticket_number.strip()
            if not stripped:
                raise ValidationError("External ticket number cannot be empty after trimming whitespace.")
        else:
            raise ValidationError("External ticket number is required.")

    def save(self, *args, **kwargs):
        import logging
        logger = logging.getLogger('quattroplus.ticket.model.save')

        logger.info(f"Saving Ticket with CRC: {self.CRC}, Detaillant: {self.Detaillant}")

        try:
            self.full_clean()
            # Populate winning_numbers from game if available
            if self.game.drawn_numbers:
                self.winning_numbers = self.game.drawn_numbers
            # Populate pos from agent if available
            if self.agent.point_of_sale:
                self.pos = self.agent.point_of_sale
            super().save(*args, **kwargs)
            # Draw numbers immediately after saving ticket
            if not self.game.drawn_numbers:
                self.game.draw_numbers()
        except Exception as e:
            logger.error(f"Error saving ticket {self.external_ticket_number}: {str(e)}", exc_info=True)
            raise

    def __str__(self):
        return f"Ticket {self.external_ticket_number} by {self.agent.username} for game {self.game.game_date}"

class Gift(BaseModel):
    """
    Model representing a gift item.
    """
    range = models.CharField(max_length=1, choices=[('A', 'A'), ('B', 'B'), ('C', 'C')])
    name = models.CharField(max_length=100)
    stock_quantity = models.PositiveIntegerField(default=0)
    image = models.CharField(max_length=255, null=True, blank=True)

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
