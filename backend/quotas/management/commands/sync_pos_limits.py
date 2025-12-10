from django.core.management.base import BaseCommand
from quotas.services.quota_pos_limits import (
    sync_pos_limits_for_all_quotas,
    cleanup_orphaned_pos_limits,
    redistribute_pos_limits_for_day
)
from django.utils import timezone


class Command(BaseCommand):
    help = 'Sync POS limits for all quotas and clean up orphaned records'

    def add_arguments(self, parser):
        parser.add_argument(
            '--cleanup',
            action='store_true',
            help='Also cleanup orphaned POS limit records',
        )
        parser.add_argument(
            '--redistribute-today',
            action='store_true',
            help='Redistribute POS limits for today',
        )

    def handle(self, *args, **options):
        self.stdout.write('Syncing POS limits for all quotas...')
        
        # Sync all quotas
        count = sync_pos_limits_for_all_quotas()
        self.stdout.write(
            self.style.SUCCESS(f'Successfully synced POS limits for {count} quotas')
        )
        
        # Optional cleanup
        if options['cleanup']:
            self.stdout.write('Cleaning up orphaned POS limit records...')
            cleaned_count = cleanup_orphaned_pos_limits()
            self.stdout.write(
                self.style.SUCCESS(f'Cleaned up {cleaned_count} orphaned records')
            )
        
        # Optional redistribution for today
        if options['redistribute_today']:
            today = timezone.now().date()
            self.stdout.write(f'Redistributing POS limits for today ({today})...')
            redistribute_pos_limits_for_day(today)
            self.stdout.write(
                self.style.SUCCESS(f'Successfully redistributed POS limits for {today}')
            )
        
        self.stdout.write(
            self.style.SUCCESS('POS limits sync completed successfully')
        )
