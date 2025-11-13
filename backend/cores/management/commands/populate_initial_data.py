from django.core.management.base import BaseCommand
from django.core.management import call_command

class Command(BaseCommand):
    help = 'Populate initial data: POS, users and gifts'

    def handle(self, *args, **options):
        self.stdout.write('Populating database with POS, users and gifts from fixtures...')
        fixtures = [
            'pos',
            'users',
            'gifts',
            'quotas'
        ]
        for fixture in fixtures:
            try:
                call_command('loaddata', f'fixtures/{fixture}.json')
                self.stdout.write(f'Successfully loaded {fixture}')
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'Failed to load {fixture}: {e}'))
        self.stdout.write(self.style.SUCCESS('Users and gifts population complete'))
