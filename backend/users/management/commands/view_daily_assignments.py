from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from users.models import CustomUser, PointOfSale, DailyPOSAssignment
from django.db.models import Count


class Command(BaseCommand):
    help = 'View daily POS assignments'

    def add_arguments(self, parser):
        parser.add_argument('--date', type=str, help='Date to view assignments (YYYY-MM-DD). Defaults to today')
        parser.add_argument('--agent', type=str, help='Filter by agent username')
        parser.add_argument('--pos', type=str, help='Filter by POS name')
        parser.add_argument('--summary', action='store_true', help='Show summary of assignments')

    def handle(self, *args, **options):
        if options['date']:
            try:
                view_date = timezone.datetime.strptime(options['date'], '%Y-%m-%d').date()
            except ValueError:
                raise CommandError('Date must be in YYYY-MM-DD format')
        else:
            view_date = timezone.now().date()

        queryset = DailyPOSAssignment.objects.filter(date=view_date, is_active=True)

        if options['agent']:
            queryset = queryset.filter(agent__username=options['agent'])

        if options['pos']:
            queryset = queryset.filter(pos__name=options['pos'])

        if options['summary']:
            self._show_summary(queryset, view_date)
        else:
            self._show_detailed_assignments(queryset, view_date)

    def _show_detailed_assignments(self, queryset, date):
        """Show detailed assignment list."""
        assignments = queryset.select_related('agent', 'pos', 'assigned_by').order_by('pos__name', 'agent__username')

        if not assignments:
            self.stdout.write(self.style.WARNING(f'No assignments found for {date}'))
            return

        self.stdout.write(self.style.SUCCESS(f'Daily POS Assignments for {date}'))
        self.stdout.write('=' * 50)

        for assignment in assignments:
            assigned_by_name = assignment.assigned_by.username if assignment.assigned_by else 'System'
            self.stdout.write(
                f"Agent: {assignment.agent.username:15} | "
                f"POS: {assignment.pos.name:20} | "
                f"Assigned by: {assigned_by_name}"
            )

    def _show_summary(self, queryset, date):
        """Show summary of assignments by POS."""
        summary = queryset.values('pos__name').annotate(
            agent_count=Count('agent')
        ).order_by('pos__name')

        if not summary:
            self.stdout.write(self.style.WARNING(f'No assignments found for {date}'))
            return

        self.stdout.write(self.style.SUCCESS(f'Summary of POS Assignments for {date}'))
        self.stdout.write('=' * 40)
        self.stdout.write(f"{'POS Name':<25} | {'Agent Count'}")
        self.stdout.write('-' * 40)

        for item in summary:
            self.stdout.write(f"{item['pos__name']:<25} | {item['agent_count']}")

        total_agents = queryset.count()
        self.stdout.write('-' * 40)
        self.stdout.write(f"{'TOTAL':<25} | {total_agents}")

        # Show agents without assignment
        all_agents = CustomUser.objects.filter(role='AGENT', is_active=True)
        assigned_agents = set(queryset.values_list('agent_id', flat=True))
        unassigned_agents = all_agents.exclude(id__in=assigned_agents)

        if unassigned_agents:
            self.stdout.write('')
            self.stdout.write(self.style.WARNING(f'Unassigned agents ({unassigned_agents.count()}):'))
            for agent in unassigned_agents:
                self.stdout.write(f'  - {agent.username}')

