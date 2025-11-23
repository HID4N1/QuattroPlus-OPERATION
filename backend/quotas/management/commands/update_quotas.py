from django.core.management.base import BaseCommand
from quotas.models import Quota
from quotas.utils import get_current_status

class Command(BaseCommand):
    help = 'Update quota statuses for past days and redistribute unused quotas'

    def handle(self, *args, **options):
        self.stdout.write('Updating quota statuses...')
        Quota.update_statuses()
        self.stdout.write('Updating actual winners...')
        get_current_status() 
        self.stdout.write('Redistributing unused quotas...')
        Quota.redistribute_unused_quotas()
        self.stdout.write(self.style.SUCCESS('Quota update and redistribution completed.'))
