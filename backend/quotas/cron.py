from django_cron import CronJobBase, Schedule
from django.core.management import call_command

class UpdateQuotasCronJob(CronJobBase):
    RUN_AT_TIMES = ['23:00']  # Run daily at 11 PM

    schedule = Schedule(run_at_times=RUN_AT_TIMES)
    code = 'quotas.update_quotas'  # Unique code for this cron job

    def do(self):
        call_command('update_quotas')
