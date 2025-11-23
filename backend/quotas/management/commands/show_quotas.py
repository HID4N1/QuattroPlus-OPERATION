from django.core.management.base import BaseCommand
from quotas.models import Quota

class Command(BaseCommand):
    help = 'Show current quota statuses'

    def handle(self, *args, **options):
        quotas = Quota.objects.all().order_by('day')
        for q in quotas:
            self.stdout.write(f"Day {q.day} - POS: {q.pos.name if q.pos else 'Global'} - Status: {q.status} - Target: {q.target_winners} - Actual: {q.actual_winners} - Unused: {q.unused_quotas}")
