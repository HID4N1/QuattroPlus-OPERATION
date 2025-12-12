
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from users.models import CustomUser, PointOfSale, DailyPOSAssignment
from django.db import transaction
from django.contrib.auth import get_user_model


class Command(BaseCommand):
    help = 'Assign agents to POS for a specific day'
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.User = get_user_model()



    def add_arguments(self, parser):
        parser.add_argument('--date', type=str, help='Date for assignment (YYYY-MM-DD). Defaults to today')
        parser.add_argument('--agent', type=str, help='Agent username to assign')
        parser.add_argument('--pos', type=str, help='POS name to assign to')
        parser.add_argument('--bulk', action='store_true', help='Use bulk assignment mode')
        parser.add_argument('--csv', type=str, help='CSV file with agent,pos mappings')


    def handle(self, *args, **options):
        # Check if running from command line (no user context)
        # For management commands, we assume admin privileges
        
        if options['date']:
            try:
                assignment_date = timezone.datetime.strptime(options['date'], '%Y-%m-%d').date()
            except ValueError:
                raise CommandError('Date must be in YYYY-MM-DD format')
        else:
            assignment_date = timezone.now().date()

        if options['bulk'] and options['csv']:
            self._bulk_assign_from_csv(options['csv'], assignment_date)
        elif options['agent'] and options['pos']:
            self._single_assignment(options['agent'], options['pos'], assignment_date)
        else:
            self.stdout.write(self.style.ERROR('Either provide --agent and --pos for single assignment, or --bulk and --csv for bulk assignment'))


    def _single_assignment(self, agent_username, pos_name, date):
        """Assign a single agent to a POS for a given date."""
        try:
            agent = CustomUser.objects.get(username=agent_username, role='AGENT')
        except CustomUser.DoesNotExist:
            raise CommandError(f'Agent {agent_username} not found or not an agent')


        try:
            pos = PointOfSale.objects.get(name=pos_name)
        except PointOfSale.DoesNotExist:
            raise CommandError(f'POS {pos_name} not found')

        with transaction.atomic():
            # Remove existing assignment for this agent on this date
            DailyPOSAssignment.objects.filter(agent=agent, date=date).delete()
            
            # Create new assignment - signals.py will handle POS activation automatically
            assignment = DailyPOSAssignment.objects.create(
                agent=agent,
                pos=pos,
                date=date,
                assigned_by=None  # Will be updated if called from admin
            )

            self.stdout.write(
                self.style.SUCCESS(f'Successfully assigned {agent_username} to {pos_name} for {date}')
            )


    def _bulk_assign_from_csv(self, csv_file, date):
        """Bulk assign agents to POS from CSV file."""
        import csv
        
        try:
            with open(csv_file, 'r') as f:
                reader = csv.DictReader(f)
                assignments = []
                errors = []

                for row_num, row in enumerate(reader, start=2):  # Start at 2 for header row
                    agent_username = row.get('agent', '').strip()
                    pos_name = row.get('pos', '').strip()

                    if not agent_username or not pos_name:
                        errors.append(f'Row {row_num}: Missing agent or pos')
                        continue


                    try:
                        agent = CustomUser.objects.get(username=agent_username, role='AGENT')
                        pos = PointOfSale.objects.get(name=pos_name)
                        
                        # POS activation will be handled by signals.py automatically
                        assignments.append((agent, pos))
                    except CustomUser.DoesNotExist:
                        errors.append(f'Row {row_num}: Agent {agent_username} not found')
                    except PointOfSale.DoesNotExist:
                        errors.append(f'Row {row_num}: POS {pos_name} not found')

                if errors:
                    self.stdout.write(self.style.ERROR('Errors found:'))
                    for error in errors:
                        self.stdout.write(f'  {error}')
                    return

                with transaction.atomic():
                    # Remove existing assignments for this date
                    DailyPOSAssignment.objects.filter(date=date).delete()
                    
                    # Create new assignments
                    for agent, pos in assignments:
                        DailyPOSAssignment.objects.create(
                            agent=agent,
                            pos=pos,
                            date=date,
                            assigned_by=None
                        )

                self.stdout.write(
                    self.style.SUCCESS(f'Successfully assigned {len(assignments)} agents for {date}')
                )

        except FileNotFoundError:
            raise CommandError(f'CSV file {csv_file} not found')
        except Exception as e:
            raise CommandError(f'Error processing CSV file: {str(e)}')

