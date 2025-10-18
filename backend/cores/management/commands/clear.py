from django.core.management.base import BaseCommand
from django.core.management import call_command

class Command(BaseCommand):
    help = 'Clear the database data'

    def handle(self, *args, **options):
        self.stdout.write('Clearing database data...')
        try:
            call_command('flush', '--no-input')
            self.stdout.write(self.style.SUCCESS('Database clearing complete'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Failed to clear database: {e}'))
