from django.core.management.base import BaseCommand
from django.core.management import call_command

class Command(BaseCommand):
    help = 'Populate the database with initial data from fixtures'

    def handle(self, *args, **options):
        self.stdout.write('Populating database from fixtures...')
        fixtures = [
            'users',
            'games',
            'gifts',
            'tickets',
            'winners',
            'quotas',
            'giftclaims',
            'giftstockhistories'
        ]
        for fixture in fixtures:
            try:
                call_command('loaddata', f'fixtures/{fixture}.json')
                self.stdout.write(f'Successfully loaded {fixture}')
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'Failed to load {fixture}: {e}'))
        self.stdout.write(self.style.SUCCESS('Database population complete'))
