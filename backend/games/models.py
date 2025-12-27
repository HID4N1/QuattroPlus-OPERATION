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
        Enhanced logic for equal POS distribution with quota compliance.
        """
        import random
        from quotas.models import Quota
        from django.db.models import Count

        # Determine game mode
        is_quatro_plus = self.ticket.Is_quatro_plus
        min_matches = 2 if is_quatro_plus else 4

        # Check quota for today's date
        today = timezone.now().date()

        try:
            quota = Quota.objects.get(day=today)
        except Quota.DoesNotExist:
            quota = Quota.objects.get_or_create(day=today, defaults={
                'target': 1000,
                'target_a': 200,
                'target_b': 300,
                'target_c': 500,
                'win_probability': 100.00
            })[0]

        # Determine gift range based on stake
        stake = self.ticket.stake
        if stake >= GIFT_RANGES['A']['min']:
            gift_range = 'A'
        elif stake >= GIFT_RANGES['B']['min']:
            gift_range = 'B'
        else:
            gift_range = 'C'

        # Enhanced assignment logic with equal POS distribution
        should_win = self._should_allow_win(quota, gift_range, today, is_quatro_plus)

        if should_win:
            # Force winning draw based on game type
            self._force_winning_draw(is_quatro_plus, min_matches)
            self._process_win(quota, gift_range, min_matches)
        else:
            # Force losing draw
            self._force_losing_draw(is_quatro_plus)

        self.status = 'completed'
        self.save()
        self.ticket.winning_numbers = self.drawn_numbers
        self.ticket.save()


    def _should_allow_win(self, quota, gift_range, today, is_quatro_plus):
        """
        Determine if a win should be allowed based on:
        1. Quota limits for the gift range (hard limit) - unless 100% win_probability
        2. Win probability from quota
        3. Gift stock availability (essential)
        """
        import random

        # Check gift stock availability (essential)
        if not Gift.objects.filter(range=gift_range, stock_quantity__gt=0).exists():
            return False

        # If win_probability is 100%, ignore all quota limits - only stock controls wins
        if quota.win_probability == 100.00:
            # Allow win as long as stock is available
            return True
        else:
            # Check if quota target for this range has been met (hard limit)
            target_attr = f'target_{gift_range.lower()}'
            actual_attr = f'actual_{gift_range.lower()}'
            target = getattr(quota, target_attr, 0)
            actual = getattr(quota, actual_attr, 0)

            if actual >= target:
                return False  # Quota for this range is already met

        # Check win probability
        probability = float(quota.win_probability)
        if random.random() * 100 < probability:
            return True
        else:
            return False



    def _check_equal_pos_distribution(self, quota, gift_range, pos_id, today):
        """
        Check if allowing a win maintains equal distribution across POS.
        """
        from quotas.services.pos_limits import get_pos_current_winners
        
        # Get all POS current distribution
        all_pos_winners = {}
        active_pos = PointOfSale.objects.filter(active=True)
        
        for pos in active_pos:
            pos_winners = get_pos_current_winners(today, pos.id)
            all_pos_winners[pos.id] = pos_winners.get(gift_range, 0)
        
        # Calculate ideal distribution
        total_target = getattr(quota, f'target_{gift_range.lower()}')
        num_pos = len(active_pos)
        
        if num_pos == 0:
            return True
            
        ideal_per_pos = total_target / num_pos
        current_pos_winners = all_pos_winners.get(pos_id, 0)
        
        # Allow win if:
        # 1. Current POS is below the average
        # 2. The difference between highest and lowest is manageable
        if current_pos_winners < ideal_per_pos:
            return True
            
        # Check if other POS are significantly behind
        max_winners = max(all_pos_winners.values())
        min_winners = min(all_pos_winners.values())
        
        # Allow win if this POS is not significantly ahead
        if current_pos_winners <= max_winners and (max_winners - min_winners) <= 2:
            return True
            
        return False

    def _force_losing_draw(self, is_quatro_plus):
        """
        Draw numbers that ensure the ticket loses while maintaining game integrity.
        """
        import random

        ticket_numbers = set(self.ticket.numbers)
        min_matches = 2 if is_quatro_plus else 4

        # Try to draw numbers with fewer matches than required
        attempts = 0
        while attempts < 100:
            candidate = random.sample(GAME_RULES['number_pool'], GAME_RULES['draw_count'])
            if is_quatro_plus:
                if len(set(candidate) & ticket_numbers) < min_matches:
                    self.drawn_numbers = candidate
                    break
            else:
                if candidate != self.ticket.numbers:
                    self.drawn_numbers = candidate
                    break
            attempts += 1
        else:
            # Fallback: draw randomly
            self.drawn_numbers = random.sample(GAME_RULES['number_pool'], GAME_RULES['draw_count'])

    def _force_winning_draw(self, is_quatro_plus, min_matches):
        """
        Draw numbers that ensure the ticket wins based on game type.
        """
        import random

        ticket_numbers = self.ticket.numbers

        if is_quatro_plus:
            # For quatro plus: ensure at least min_matches (2) numbers match
            # Keep the ticket numbers and replace some to ensure winning
            drawn = ticket_numbers.copy()
            # Replace some numbers to ensure we have at least min_matches matches
            num_to_replace = GAME_RULES['draw_count'] - min_matches
            if num_to_replace > 0:
                # Get numbers not in ticket to replace with
                available_numbers = [n for n in GAME_RULES['number_pool'] if n not in ticket_numbers]
                if len(available_numbers) >= num_to_replace:
                    replace_indices = random.sample(range(GAME_RULES['draw_count']), num_to_replace)
                    for i, idx in enumerate(replace_indices):
                        drawn[idx] = available_numbers[i]
            self.drawn_numbers = drawn
        else:
            # For regular quatro: exact match required
            self.drawn_numbers = ticket_numbers.copy()

    def _process_win(self, quota, gift_range, min_matches):
        """
        Process a winning ticket with proper gift assignment.
        """
        # Check if ticket actually won
        if self.ticket.Is_quatro_plus:
            matches = len(set(self.ticket.numbers) & set(self.drawn_numbers))
            won = matches >= min_matches
        else:
            won = self.ticket.numbers == self.drawn_numbers
            matches = GAME_RULES['draw_count'] if won else 0

        if won and Gift.objects.filter(range=gift_range, stock_quantity__gt=0).exists():
            # Create winner with enhanced gift selection
            winner = Winner.objects.create(ticket=self.ticket, matches_count=matches)
            
            # Update quota counters
            quota.actual += 1
            if gift_range == 'A':
                quota.actual_a += 1
            elif gift_range == 'B':
                quota.actual_b += 1
            elif gift_range == 'C':
                quota.actual_c += 1

            # Check if all range targets are met
            if (quota.actual_a >= quota.target_a and
                quota.actual_b >= quota.target_b and
                quota.actual_c >= quota.target_c):
                quota.status = 'completed'

            quota.save()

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
    image = models.ImageField(upload_to='tickets/%Y/%m/%d/', null=True, blank=True)  # Scanned ticket image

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
            # Populate pos from agent's daily assignment for game date
            if self.agent:
                # Get POS from daily assignment for the game date
                daily_pos = self.agent.get_current_pos(self.game.game_date)
                if daily_pos:
                    self.pos = daily_pos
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
        Assign a gift based on the range with equal distribution logic.
        Ensures gifts are distributed equally across POS within each range.
        """
        if not self.gift:
            gift_range = self.determine_gift_range()
            gift = self._select_gift_with_equal_distribution(gift_range)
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

    def _select_gift_with_equal_distribution(self, gift_range):
        """
        Select gift with equal distribution logic across POS.
        """
        gifts_in_range = Gift.objects.filter(range=gift_range, stock_quantity__gt=0).order_by('stock_quantity')
        
        if not gifts_in_range.exists():
            return None
            
        # Get POS ID for this winner
        pos_id = self.ticket.pos_id if self.ticket.pos else None
        
        if not pos_id:
            # No POS info, use simple FIFO
            return gifts_in_range.first()
        
        # Get current distribution stats per gift type for this POS
        gift_distribution = self._get_pos_gift_distribution(gift_range, pos_id)
        
        # Find gift types that need more distribution for this POS
        min_gift_count = min(gift_distribution.values()) if gift_distribution else 0
        
        # Try to assign gift that this POS has received least of
        for gift in gifts_in_range:
            gift_count = gift_distribution.get(gift.id, 0)
            if gift_count == min_gift_count:
                return gift
        
        # Fallback: return gift with lowest stock
        return gifts_in_range.first()

    def _get_pos_gift_distribution(self, gift_range, pos_id):
        """
        Get distribution statistics for gifts in a range for a specific POS.
        Returns dict: {gift_id: count}
        """
        distribution = {}
        
        gifts_in_range = Gift.objects.filter(range=gift_range)
        
        for gift in gifts_in_range:
            count = Winner.objects.filter(
                gift=gift,
                ticket__pos_id=pos_id,
                ticket__game__game_date=timezone.now().date()
            ).count()
            distribution[gift.id] = count
            
        return distribution

    def save(self, *args, **kwargs):
        self.assign_gift()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Winner: {self.ticket.agent.username} - Gift: {self.gift.name if self.gift else 'None'}"
