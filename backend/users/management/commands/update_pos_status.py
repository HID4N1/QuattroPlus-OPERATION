from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from users.signals import _update_all_pos_status_for_date
from users.models import DailyPOSAssignment


class Command(BaseCommand):
    help = 'Update POS active status based on daily assignments for a specific date'

    def add_arguments(self, parser):
        parser.add_argument('--date', type=str, help='Date to update POS status for (YYYY-MM-DD). Defaults to today')
        parser.add_argument('--dry-run', action='store_true', help='Show what would be updated without making changes')


    def handle(self, *args, **options):
        # Always work with today's date for POS status updates
        today = timezone.now().date()
        
        if options['date']:
            try:
                requested_date = timezone.datetime.strptime(options['date'], '%Y-%m-%d').date()
                if requested_date != today:
                    self.stdout.write(
                        self.style.WARNING(f'POS status is only updated for today ({today}). Showing info for {requested_date}...')
                    )
            except ValueError:
                raise CommandError('Date must be in YYYY-MM-DD format')

        self.stdout.write(f'{"[DRY RUN] " if options["dry_run"] else ""}Updating POS status for today ({today})...')
        
        try:
            # Get current assignment status for today
            assignments = DailyPOSAssignment.objects.filter(
                date=today, 
                is_active=True
            ).select_related('pos')
            
            pos_with_assignments = set(assignments.values_list('pos', flat=True).distinct())
            
            if options['dry_run']:
                self.stdout.write(f'POS with active assignments for today ({today}):')
                for pos_id in pos_with_assignments:
                    pos = assignments.filter(pos_id=pos_id).first().pos
                    self.stdout.write(f'  - {pos.name} (ID: {pos_id})')
                
                if not pos_with_assignments:
                    self.stdout.write('  No active assignments found for today')
                    
                self.stdout.write(self.style.WARNING('[DRY RUN] No changes made'))
                return
            
            # Perform the actual update
            from users.signals import update_pos_status_for_today
            update_pos_status_for_today()
            
            self.stdout.write(
                self.style.SUCCESS(f'Successfully updated POS status for today ({today})')
            )
            self.stdout.write(f'Active POS count: {len(pos_with_assignments)}')
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error updating POS status: {str(e)}')
            )
            raise CommandError(f'POS status update failed: {str(e)}')
