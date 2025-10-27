from django.core.management.base import BaseCommand
from django.core.management import call_command

class Command(BaseCommand):
    help = 'Populate the database with users and gifts data from fixtures'

    def handle(self, *args, **options):
        self.stdout.write('Populating database with users and gifts from fixtures...')
        fixtures = [
            'users',
            'gifts'
        ]
        for fixture in fixtures:
            try:
                call_command('loaddata', f'fixtures/{fixture}.json')
                self.stdout.write(f'Successfully loaded {fixture}')
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'Failed to load {fixture}: {e}'))
        self.stdout.write(self.style.SUCCESS('Users and gifts population complete'))
