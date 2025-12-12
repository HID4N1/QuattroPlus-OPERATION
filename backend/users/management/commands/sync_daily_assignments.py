from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from users.models import DailyPOSAssignment
from django.db import transaction


class Command(BaseCommand):
    help = 'Synchronize agent point_of_sale fields with daily assignments for today'

    def add_arguments(self, parser):
        parser.add_argument('--date', type=str, help='Date to sync assignments for (YYYY-MM-DD). Defaults to today')


    def handle(self, *args, **options):
        if options['date']:
            try:
                sync_date = timezone.datetime.strptime(options['date'], '%Y-%m-%d').date()
            except ValueError:
                raise CommandError('Date must be in YYYY-MM-DD format')
        else:
            sync_date = timezone.now().date()

        self.stdout.write(f'Synchronizing daily assignments for {sync_date}...')
        
        try:
            with transaction.atomic():
                # Get all agents who have daily assignments for this date
                assignments = DailyPOSAssignment.objects.filter(
                    date=sync_date, 
                    is_active=True
                ).select_related('agent')
                
                updated_count = 0
                for assignment in assignments:
                    # Update agent's point_of_sale field to match today's assignment
                    if assignment.agent.point_of_sale != assignment.pos:
                        assignment.agent.point_of_sale = assignment.pos
                        assignment.agent.save(update_fields=['point_of_sale'])
                        updated_count += 1
                        self.stdout.write(
                            f"Updated {assignment.agent.username} -> {assignment.pos.name}"
                        )


                # Import and call the centralized POS update function
                from users.signals import update_pos_status_for_today
                update_pos_status_for_today()

                self.stdout.write(
                    self.style.SUCCESS(f'Successfully synchronized {updated_count} agent assignments for {sync_date}')
                )
                
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error synchronizing assignments: {str(e)}')
            )
            raise CommandError(f'Synchronization failed: {str(e)}')

