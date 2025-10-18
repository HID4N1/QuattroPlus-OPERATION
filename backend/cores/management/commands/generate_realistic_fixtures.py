from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import date, timedelta
import random
from users.models import CustomUser, PointOfSale
from games.models import Game, Ticket, Gift, Winner
from quotas.models import Quota
from cores.constants import INITIAL_QUOTA_TARGETS, GIFT_RANGES, GAME_RULES

class Command(BaseCommand):
    help = 'Generate realistic fixtures for testing with 500 tickets per day'

    def handle(self, *args, **options):
        self.stdout.write('Generating realistic fixtures...')

        # Assume POS and users are already created via existing fixtures
        # Create gifts if not exist
        gifts = {}
        for range_key, range_data in GIFT_RANGES.items():
            gift, created = Gift.objects.get_or_create(
                range=range_key,
                defaults={'name': f'Gift {range_key}', 'stock_quantity': 1000 if range_key == 'A' else 2000 if range_key == 'B' else 500}
            )
            gifts[range_key] = gift

        # Create quotas for 12 days
        start_date = date(2025, 10, 1)
        for day in range(1, 13):
            game_date = start_date + timedelta(days=day-1)
            Quota.objects.get_or_create(
                day=day,
                defaults={'target_winners': INITIAL_QUOTA_TARGETS[day]}
            )

        # Create games for 12 days
        games = {}
        for day in range(1, 13):
            game_date = start_date + timedelta(days=day-1)
            game, created = Game.objects.get_or_create(
                game_date=game_date,
                defaults={'status': 'completed' if day <= 5 else 'active'}
            )
            if created and game.status == 'completed':
                game.draw_numbers()
            games[day] = game

        # Get agents
        agents = list(CustomUser.objects.filter(role='AGENT'))

        # For each day, create tickets: target for completed days, decreasing for active days
        active_day_winners = {6: 400, 7: 350, 8: 300, 9: 250, 10: 200, 11: 150, 12: 100}
        for day in range(1, 13):
            game = games[day]
            if day <= 5:
                target_tickets = INITIAL_QUOTA_TARGETS[day]
                target_winners = INITIAL_QUOTA_TARGETS[day]
            else:
                target_winners = active_day_winners[day]
                target_tickets = 500  # Keep 500 tickets per day
            tickets_created = 0
            winners_created = 0
            for _ in range(target_tickets):
                agent = random.choice(agents)
                stake = random.choice([7.5, 12.0, 50.0])  # Based on GIFT_RANGES
                numbers = random.sample(GAME_RULES['number_pool'], GAME_RULES['draw_count'])
                external_num = f'EXT{day:02d}{tickets_created+1:04d}'
                ticket = Ticket.objects.create(
                    agent=agent,
                    external_ticket_number=external_num,
                    numbers=numbers,
                    stake=stake,
                    game=game
                )
                tickets_created += 1

                # Create winners for completed days and some for active days
                if (game.status == 'completed' and winners_created < target_winners) or (game.status == 'active' and winners_created < target_winners):
                    winner = Winner.objects.create(
                        ticket=ticket,
                        matches_count=4  # Full match for realism
                    )
                    winners_created += 1
                    # Assign gift
                    if stake >= 50:
                        gift_range = 'A'
                    elif stake >= 12:
                        gift_range = 'B'
                    else:
                        gift_range = 'C'
                    gift = gifts[gift_range]
                    if gift.stock_quantity > 0:
                        winner.gift = gift
                        gift.stock_quantity -= 1
                        gift.save()
                    winner.save()

            # Update quota actual_winners
            quota = Quota.objects.get(day=day)
            quota.actual_winners = winners_created
            if winners_created >= quota.target_winners:
                quota.status = 'completed'
            quota.save()

            self.stdout.write(f'Day {day}: {tickets_created} tickets, {winners_created} winners')

        self.stdout.write(self.style.SUCCESS('Realistic fixtures generated'))
