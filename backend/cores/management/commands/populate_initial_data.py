from django.core.management.base import BaseCommand
from django.core.management import call_command
from quotas.models import Quota

class Command(BaseCommand):
    help = 'Populate initial data: POS, users, gifts, and quotas'

    def handle(self, *args, **options):
        self.stdout.write('Populating database with POS, users, gifts, and quotas...')
        fixtures = [
            'pos',
            'users',
            'gifts'
        ]
        for fixture in fixtures:
            try:
                call_command('loaddata', f'fixtures/{fixture}.json')
                self.stdout.write(f'Successfully loaded {fixture}')
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'Failed to load {fixture}: {e}'))

        # # Create quotas dynamically from constants
        # try:
        #     Quota.initialize_quotas()
        #     self.stdout.write('Successfully initialized quotas from constants')
        # except Exception as e:
        #     self.stdout.write(self.style.ERROR(f'Failed to initialize quotas: {e}'))

        # Create dev quotas directly
        try:
            Quota.initialize_quotas(is_production=False)
            self.stdout.write('Successfully initialized dev quotas')
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Failed to initialize dev quotas: {e}'))

        self.stdout.write(self.style.SUCCESS('Initial data population complete'))
